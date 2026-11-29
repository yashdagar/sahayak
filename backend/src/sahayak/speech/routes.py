import base64
import hashlib
import logging

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from redis.exceptions import RedisError

from sahayak.core.rate_limit import rate_limit
from sahayak.speech.sarvam import Heard, Language, Mode, Speech, SpeechUnavailable

logger = logging.getLogger("sahayak.speech")
router = APIRouter(prefix="/api/speech", tags=["speech"])

NO_SARVAM_KEY = "Speech is off: SARVAM_API_KEY is not set."
CACHE_SECONDS = 30 * 24 * 3600
LIMIT = Depends(rate_limit("speech", "speech_rate_limit"))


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
    request: Request, language: Heard = "hi-IN", mode: Mode = "transcribe"
) -> Transcript:
    speech = speech_of(request)
    audio = await request.body()
    if not audio:
        return Transcript(transcript="", language=language)
    text = await speech.transcribe(audio, language, mode)
    return Transcript(transcript=text, language=language)


@router.post("/speak", dependencies=[LIMIT])
async def speak(body: SpeakRequest, request: Request) -> Response:
    speech = speech_of(request)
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
        await redis.set(key, base64.b64encode(audio).decode(), ex=CACHE_SECONDS)
    except RedisError:
        logger.warning("speech.cache_failed")
    return Response(audio, media_type="audio/wav")
