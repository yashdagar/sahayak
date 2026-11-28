from sahayak.agents.providers.base import OpenAICompatibleModel

SARVAM_MODEL = "sarvam-105b"


class SarvamModel(OpenAICompatibleModel):
    name = "sarvam"
    url = "https://api.sarvam.ai/v1/chat/completions"

    def headers(self) -> dict[str, str]:
        return {"api-subscription-key": self.api_key}
