import base64
import json

import httpx

from sahayak.speech.sarvam import Heard, Language, Mode, SarvamSpeech
from tests.conftest import MakeClient

WAV = b"RIFF0000WAVEfmt "


class FakeSpeech:
    def __init__(self) -> None:
        self.heard: list[tuple[bytes, str, str]] = []
        self.spoken: list[tuple[str, str]] = []

    async def transcribe(self, audio: bytes, language: Heard, mode: Mode = "transcribe") -> str:
        self.heard.append((audio, language, mode))
        return "मेरा नाम कमला है"

    async def speak(self, text: str, language: Language) -> bytes:
        self.spoken.append((text, language))
        return WAV


async def test_a_line_spoken_twice_is_made_by_sarvam_once(make_client: MakeClient) -> None:
    speech = FakeSpeech()
    async with make_client(speech=speech) as client:
        for _ in range(2):
            response = await client.post(
                "/api/speech/speak", json={"text": "नमस्ते", "language": "hi-IN"}
            )
            assert response.content == WAV
            assert response.headers["content-type"] == "audio/wav"

    assert speech.spoken == [("नमस्ते", "hi-IN")]


async def test_audio_can_be_heard_in_an_unknown_language_and_written_in_latin(
    make_client: MakeClient,
) -> None:
    speech = FakeSpeech()
    async with make_client(speech=speech) as client:
        response = await client.post(
            "/api/speech/transcribe",
            params={"language": "unknown", "mode": "translit"},
            content=WAV,
            headers={"content-type": "audio/wav"},
        )

    assert response.json() == {"transcript": "मेरा नाम कमला है", "language": "unknown"}
    assert speech.heard == [(WAV, "unknown", "translit")]


async def test_without_a_sarvam_key_speech_is_unavailable(make_client: MakeClient) -> None:
    async with make_client() as client:
        response = await client.post("/api/speech/speak", json={"text": "नमस्ते"})

    assert response.status_code == 503
    assert response.json()["code"] == "speech_unavailable"


async def test_sarvam_is_sent_the_configured_models_voice_and_key() -> None:
    sent: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        if request.url.path == "/text-to-speech":
            return httpx.Response(200, json={"audios": [base64.b64encode(WAV).decode()]})
        return httpx.Response(200, json={"transcript": " haan ", "language_code": "hi-IN"})

    speech = SarvamSpeech(
        "key-1",
        stt_model="saaras:v4",
        tts_model="bulbul:v4-flash",
        voices={"hi-IN": "ritu_hi_conversation", "en-IN": "ritu_en_edtech"},
        pace=0.9,
        client=httpx.AsyncClient(transport=httpx.MockTransport(answer)),
    )

    assert await speech.speak("नमस्ते", "hi-IN") == WAV
    assert await speech.transcribe(WAV, "hi-IN") == "haan"

    tts, stt = sent
    assert tts.headers["api-subscription-key"] == "key-1"
    assert json.loads(tts.content) == {
        "text": "नमस्ते",
        "language_code": "hi-IN",
        "speaker": "ritu_hi_conversation",
        "model": "bulbul:v4-flash",
        "pace": 0.9,
        "output_audio_codec": "wav",
    }
    assert b'name="model"\r\n\r\nsaaras:v4' in stt.content
    assert b'name="language_code"\r\n\r\nhi-IN' in stt.content
