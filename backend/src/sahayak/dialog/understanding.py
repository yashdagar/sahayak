NO_LLM_KEY = "LLM key not set. Add GROQ_API_KEY or GEMINI_API_KEY to .env and restart."


class UnderstandingUnavailable(Exception):
    def __init__(self, detail: str, retry_after: float | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.retry_after = retry_after
