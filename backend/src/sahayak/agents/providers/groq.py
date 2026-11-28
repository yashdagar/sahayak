from sahayak.agents.providers.base import OpenAICompatibleModel


class GroqModel(OpenAICompatibleModel):
    name = "groq"
    url = "https://api.groq.com/openai/v1/chat/completions"
    model_env = "GROQ_MODEL"
