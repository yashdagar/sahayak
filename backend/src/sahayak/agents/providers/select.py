import httpx

from sahayak.agents.providers.chain import NamedModel, ProviderChain
from sahayak.agents.providers.gemini import GeminiModel
from sahayak.agents.providers.groq import GroqModel
from sahayak.agents.providers.sarvam import SarvamModel
from sahayak.core.config import Settings
from sahayak.dialog.understanding import NO_LLM_KEY, UnderstandingUnavailable


def language_model(settings: Settings, client: httpx.AsyncClient | None = None) -> ProviderChain:
    if not settings.has_llm:
        raise UnderstandingUnavailable(NO_LLM_KEY)
    http = client or httpx.AsyncClient()
    providers: list[NamedModel] = []
    if settings.groq_api_key:
        providers.append(GroqModel(settings.groq_api_key, model=settings.groq_model, client=http))
    if settings.gemini_api_key:
        providers.append(
            GeminiModel(settings.gemini_api_key, model=settings.gemini_model, client=http)
        )
    if settings.sarvam_api_key:
        providers.append(
            SarvamModel(settings.sarvam_api_key, model=settings.sarvam_model, client=http)
        )
    return ProviderChain(providers)
