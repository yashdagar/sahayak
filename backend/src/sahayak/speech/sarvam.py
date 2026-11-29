import base64
import logging
from typing import Literal, Protocol

import httpx

logger = logging.getLogger("sahayak.speech")

BASE_URL = "https://api.sarvam.ai"
Language = Literal["hi-IN", "en-IN"]
Heard = Literal["hi-IN", "en-IN", "unknown"]
Mode = Literal["transcribe", "translit"]


class SpeechUnavailable(RuntimeError):
    def __init__(self, detail: str, retry_after: float | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.retry_after = retry_after


class Speech(Protocol):
    async def transcribe(self, audio: bytes, language: Heard, mode: Mode = "transcribe") -> str: ...

    async def speak(self, text: str, language: Language) -> bytes: ...


class SarvamSpeech:
    def __init__(
        self,
        api_key: str,
        *,
        stt_model: str,
        tts_model: str,
        voices: dict[Language, str],
        pace: float,
        client: httpx.AsyncClient | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.api_key = api_key
        self.stt_model = stt_model
        self.tts_model = tts_model
        self.voices = voices
        self.pace = pace
        self.client = client or httpx.AsyncClient(base_url=BASE_URL)
        self.timeout = timeout

    async def _post(
        self,
        path: str,
        *,
        files: dict[str, tuple[str, bytes, str]] | None = None,
        data: dict[str, str] | None = None,
        json: dict[str, object] | None = None,
    ) -> dict[str, object]:
        headers = {"api-subscription-key": self.api_key}
        try:
            response = await self.client.post(
                f"{BASE_URL}{path}",
                headers=headers,
                timeout=self.timeout,
                files=files,
                data=data,
                json=json,
            )
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise SpeechUnavailable(f"sarvam: {type(exc).__name__}") from None
        if response.status_code == 429:
            retry = response.headers.get("retry-after")
            raise SpeechUnavailable("sarvam: rate limited", float(retry) if retry else None)
        if response.status_code >= 400:
            logger.warning(
                "speech.rejected",
                extra={"fields": {"path": path, "status": response.status_code}},
            )
            raise SpeechUnavailable(f"sarvam: status {response.status_code}")
        body = response.json()
        if not isinstance(body, dict):
            raise SpeechUnavailable("sarvam: response was not an object")
        return body

    async def transcribe(self, audio: bytes, language: Heard, mode: Mode = "transcribe") -> str:
        data = await self._post(
            "/speech-to-text",
            files={"file": ("speech.wav", audio, "audio/wav")},
            data={"model": self.stt_model, "mode": mode, "language_code": language},
        )
        transcript = data.get("transcript")
        return transcript.strip() if isinstance(transcript, str) else ""

    async def speak(self, text: str, language: Language) -> bytes:
        data = await self._post(
            "/text-to-speech",
            json={
                "text": text,
                "language_code": language,
                "speaker": self.voices[language],
                "model": self.tts_model,
                "pace": self.pace,
                "output_audio_codec": "wav",
            },
        )
        audios = data.get("audios")
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            raise SpeechUnavailable("sarvam: no audio in the response")
        return base64.b64decode(audios[0])
