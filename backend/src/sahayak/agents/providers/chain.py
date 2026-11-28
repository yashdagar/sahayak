import logging
import time
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from typing import Protocol

from sahayak.agents.llm import LanguageModel, LanguageModelUnavailable, Message
from sahayak.agents.providers.base import ProviderDown, RateLimited

logger = logging.getLogger("sahayak.llm")
DEFAULT_COOLDOWN = 30.0
SWITCHES: ContextVar[list[tuple[str, str]] | None] = ContextVar("llm_switches", default=None)


class NamedModel(LanguageModel, Protocol):
    name: str


class AllProvidersUnavailable(LanguageModelUnavailable):
    def __init__(self, tried: list[str], retry_after: float | None) -> None:
        super().__init__(f"No language model answered ({', '.join(tried) or 'all cooling down'}).")
        self.retry_after = retry_after


class ProviderChain:
    def __init__(
        self,
        providers: Sequence[NamedModel],
        *,
        clock: Callable[[], float] = time.monotonic,
        default_cooldown: float = DEFAULT_COOLDOWN,
    ) -> None:
        if not providers:
            raise ValueError("A provider chain needs at least one provider.")
        self.providers = list(providers)
        self.clock = clock
        self.default_cooldown = default_cooldown
        self.cooling_until: dict[str, float] = {}

    @property
    def names(self) -> list[str]:
        return [p.name for p in self.providers]

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        tried: list[str] = []
        previous: str | None = None
        for provider in self.providers:
            if self.clock() < self.cooling_until.get(provider.name, 0.0):
                continue
            if previous is not None:
                logger.warning(
                    "llm.provider_switched",
                    extra={"fields": {"from": previous, "to": provider.name}},
                )
                sink = SWITCHES.get()
                if sink is not None:
                    sink.append((previous, provider.name))
            try:
                return await provider.complete(messages, json_schema=json_schema)
            except RateLimited as exc:
                wait = exc.retry_after if exc.retry_after is not None else self.default_cooldown
                self.cooling_until[provider.name] = self.clock() + wait
            except ProviderDown:
                pass
            tried.append(provider.name)
            previous = provider.name
        raise AllProvidersUnavailable(tried, self.retry_after())

    def retry_after(self) -> float | None:
        now = self.clock()
        waits = [until - now for until in self.cooling_until.values() if until > now]
        return round(min(waits), 1) if waits else None
