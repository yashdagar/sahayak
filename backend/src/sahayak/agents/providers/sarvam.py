from sahayak.agents.providers.base import OpenAICompatibleModel


class SarvamModel(OpenAICompatibleModel):
    name = "sarvam"
    url = "https://api.sarvam.ai/v1/chat/completions"
    model_env = "SARVAM_MODEL"

    def headers(self) -> dict[str, str]:
        return {"api-subscription-key": self.api_key}
