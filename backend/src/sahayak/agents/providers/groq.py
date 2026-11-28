from sahayak.agents.providers.base import OpenAICompatibleModel

GROQ_MODEL = "llama-3.3-70b-versatile"


class GroqModel(OpenAICompatibleModel):
    name = "groq"
    url = "https://api.groq.com/openai/v1/chat/completions"
