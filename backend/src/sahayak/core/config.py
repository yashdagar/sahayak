import secrets
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./sahayak.db"
    seed_demo_data: bool = False

    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_issuer: str = "sahayak"
    access_token_minutes: int = 15
    refresh_token_days: int = 14

    cors_origins: str = "http://localhost:3000"
    trusted_proxy_hops: int = 1

    login_max_failures: int = 5
    lockout_minutes: int = 15
    max_body_bytes: int = 1_048_576

    global_rate_limit: int = 120
    global_rate_window_seconds: float = 60
    auth_rate_limit: int = 10
    auth_rate_window_seconds: float = 60
    understand_rate_limit: int = 40
    anonymous_daily_budget: int = 3000

    sarvam_api_key: str | None = None
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v4-flash"
    sarvam_voice_hi: str = "ritu_hi_conversation"
    sarvam_voice_en: str = "ritu_en_edtech"
    sarvam_pace: float = 0.9
    speech_rate_limit: int = 60
    speech_cache_daily_bytes: int = 64 * 1024 * 1024
    widow_age_max: int | None = None
    portal_mock_step_seconds: float = 45.0
    apisetu_client_id: str | None = None
    apisetu_api_key: str | None = None
    apisetu_base_url: str = "https://apisetu.gov.in/edistrictup/v3"
    portal_mock_down: bool = False
    portal_mode: str = "mock"
    mem0_api_key: str | None = None
    mem0_base_url: str = "https://api.mem0.ai"
    collect_documents: bool = False
    mockgov_enabled: bool | None = None
    mockgov_client_id: str = "demo-client"
    mockgov_api_key: str = "demo-key"
    mockgov_otp: str = "123456"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    mail_from: str | None = None
    app_url: str | None = None
    reset_token_minutes: int = 30
    groq_api_key: str | None = None
    gemini_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    gemini_model: str = "gemini-3.5-flash-lite"

    @field_validator("*", mode="before")
    @classmethod
    def unquote(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        text = value.strip()
        if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
            text = text[1:-1].strip()
        return text

    @field_validator("database_url")
    @classmethod
    def async_driver(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme not in ("postgres", "postgresql", "postgresql+asyncpg"):
            return value
        query = []
        for key, item in parse_qsl(parts.query):
            if key == "sslmode":
                query.append(("ssl", item))
            elif key != "channel_binding":
                query.append((key, item))
        return urlunsplit(parts._replace(scheme="postgresql+asyncpg", query=urlencode(query)))

    @model_validator(mode="after")
    def strong_secret(self) -> "Settings":
        given = "jwt_secret" in self.model_fields_set
        if given and len(self.jwt_secret) >= 32:
            return self
        if self.environment == "production":
            raise ValueError("JWT_SECRET must be set to at least 32 characters in production.")
        self.jwt_secret = secrets.token_urlsafe(48)
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def mockgov_on(self) -> bool:
        if self.mockgov_enabled is not None:
            return self.mockgov_enabled
        return self.environment != "production"

    @property
    def public_url(self) -> str:
        if self.app_url:
            return self.app_url.rstrip("/")
        origins = self.cors_origin_list
        return origins[0].rstrip("/") if origins else "http://localhost:3000"

    @property
    def has_llm(self) -> bool:
        return bool(self.groq_api_key or self.gemini_api_key)

    @property
    def features(self) -> dict[str, bool]:
        return {
            "sarvam": bool(self.sarvam_api_key),
            "llm": self.has_llm,
            "memory": self.has_llm,
            "password_reset": bool(self.smtp_host and self.mail_from),
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
