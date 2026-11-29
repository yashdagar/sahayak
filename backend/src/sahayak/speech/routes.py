import base64
import hashlib
import logging
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from redis.exceptions import RedisError

from sahayak.core.budget import DAY_SECONDS, anonymous_budget
from sahayak.core.rate_limit import rate_limit
from sahayak.speech.sarvam import Heard, Language, Mode, Speech, SpeechUnavailable

logger = logging.getLogger("sahayak.speech")
router = APIRouter(prefix="/api/speech", tags=["speech"])

NO_SARVAM_KEY = "Speech is off: SARVAM_API_KEY is not set."
BUSY = "Speech is busy for today."
CACHE_SECONDS = DAY_SECONDS
ANONYMOUS_MAX_CHARS = 300
PERSONAL_NUMBER = re.compile(r"\d{4,}")
LIMIT = Depends(rate_limit("speech", "speech_rate_limit"))
SignedIn = Annotated[bool, Depends(anonymous_budget("speech", lambda: SpeechUnavailable(BUSY)))]


class Transcript(BaseModel):
    transcript: str
    language: Heard


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    language: Language = "hi-IN"


def speech_of(request: Request) -> Speech:
    speech: Speech | None = request.app.state.speech
    if speech is None:
        raise SpeechUnavailable(NO_SARVAM_KEY)
    return speech


def cache_key(request: Request, body: SpeakRequest) -> str:
    s = request.app.state.settings
    voice = s.sarvam_voice_hi if body.language == "hi-IN" else s.sarvam_voice_en
    raw = f"{s.sarvam_tts_model}|{voice}|{s.sarvam_pace}|{body.language}|{body.text}"
    return "speech:tts:" + hashlib.sha256(raw.encode()).hexdigest()


@router.post("/transcribe", dependencies=[LIMIT])
async def transcribe(
    request: Request, _: SignedIn, language: Heard = "hi-IN", mode: Mode = "transcribe"
) -> Transcript:
    speech = speech_of(request)
    audio = await request.body()
    if not audio:
        return Transcript(transcript="", language=language)
    text = await speech.transcribe(audio, language, mode)
    return Transcript(transcript=text, language=language)


async def cache_audio(request: Request, key: str, audio: bytes) -> None:
    settings = request.app.state.settings
    redis = request.app.state.redis
    encoded = base64.b64encode(audio).decode()
    budget = "speech:tts:bytes"
    used = int(await redis.incrby(budget, len(encoded)))
    if used == len(encoded):
        await redis.expire(budget, CACHE_SECONDS)
    if used > settings.speech_cache_daily_bytes:
        return
    await redis.set(key, encoded, ex=CACHE_SECONDS)


@router.post("/speak", dependencies=[LIMIT])
async def speak(body: SpeakRequest, request: Request, signed_in: SignedIn) -> Response:
    speech = speech_of(request)
    if not signed_in and len(body.text) > ANONYMOUS_MAX_CHARS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Without signing in, speak at most {ANONYMOUS_MAX_CHARS} characters at a time.",
        )
    if PERSONAL_NUMBER.search(body.text):
        return Response(await speech.speak(body.text, body.language), media_type="audio/wav")
    redis = request.app.state.redis
    key = cache_key(request, body)
    try:
        cached = await redis.get(key)
    except RedisError:
        cached = None
    if cached:
        return Response(base64.b64decode(cached), media_type="audio/wav")
    audio = await speech.speak(body.text, body.language)
    try:
        await cache_audio(request, key, audio)
    except RedisError:
        logger.warning("speech.cache_failed")
    return Response(audio, media_type="audio/wav")
