from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.dialog.events import Event
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.models import Application
from sahayak.forms.start import (
    active_application,
    cancel_active,
    check_rules,
    consent_to,
    declare_active,
    open_application_for,
    set_active_values,
)

Clock = Callable[[], datetime]


def system_clock() -> datetime:
    return datetime.now(UTC)


class Applications(Protocol):
    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], names: Mapping[str, str]
    ) -> list[Event]: ...

    async def current(self) -> ApplicationState | None: ...

    async def set_values(self, values: Mapping[str, object], source: str) -> list[Event]: ...

    async def declare(self, text_hi: str, text_en: str) -> list[Event]: ...

    async def submit(
        self, speaker: str, reference: str | None = None
    ) -> tuple[ApplicationState, list[Event]]: ...

    async def cancel(self) -> list[Event]: ...


@dataclass
class DbApplications:
    session: AsyncSession
    conversation_id: str
    user_id: str
    clock: Clock = system_clock

    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], names: Mapping[str, str]
    ) -> list[Event]:
        _, _, events = await open_application_for(
            self.session,
            conversation_id=self.conversation_id,
            user_id=self.user_id,
            confirmed=confirmed,
            scheme_id=scheme_id,
            names=names,
        )
        await self.session.flush()
        return events

    async def current(self) -> ApplicationState | None:
        row: Application | None = await active_application(self.session, self.conversation_id)
        return ApplicationState.model_validate(row.state) if row else None

    async def set_values(self, values: Mapping[str, object], source: str) -> list[Event]:
        today = self.clock().date()
        _, _, events = await set_active_values(
            self.session, self.conversation_id, values, today, source
        )
        return events

    async def declare(self, text_hi: str, text_en: str) -> list[Event]:
        _, _, events = await declare_active(
            self.session, self.conversation_id, text_hi, text_en, self.clock()
        )
        return events

    async def submit(
        self, speaker: str, reference: str | None = None
    ) -> tuple[ApplicationState, list[Event]]:
        _, state, events = await consent_to(
            self.session, self.conversation_id, True, self.clock(), speaker, reference
        )
        return state, events

    async def cancel(self) -> list[Event]:
        _, _, events = await cancel_active(self.session, self.conversation_id)
        return events


@dataclass
class MemoryApplications:
    started: list[str] = field(default_factory=list)
    states: list[ApplicationState] = field(default_factory=list)
    clock: Clock = system_clock

    def _open(self) -> ApplicationState | None:
        last = self.states[-1] if self.states else None
        if last is None or last.status in {flow.Status.submitted, flow.Status.cancelled}:
            return None
        return None if flow.is_legacy(last) else last

    def _active(self) -> ApplicationState:
        state = self._open()
        if state is None:
            raise FlowError(404, "There is no open application.", "कोई खुला आवेदन नहीं है।")
        return state

    def _keep(self, state: ApplicationState) -> None:
        self.states[-1] = state

    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], names: Mapping[str, str]
    ) -> list[Event]:
        check_rules(scheme_id, confirmed)
        if self._open() is not None:
            raise FlowError(409, "An application is already open.", "एक आवेदन पहले से खुला है।")
        state, events = flow.open_application(scheme_id, {**confirmed, **names})
        self.started.append(scheme_id)
        self.states.append(state)
        return events

    async def current(self) -> ApplicationState | None:
        return self._open()

    async def set_values(self, values: Mapping[str, object], source: str) -> list[Event]:
        state, events = flow.set_values(self._active(), values, self.clock().date(), source)
        self._keep(state)
        return events

    async def declare(self, text_hi: str, text_en: str) -> list[Event]:
        state, events = flow.declare(self._active(), text_hi, text_en, self.clock())
        self._keep(state)
        return events

    async def submit(
        self, speaker: str, reference: str | None = None
    ) -> tuple[ApplicationState, list[Event]]:
        state, events = flow.consent(
            self._active(), True, self.clock(), speaker=speaker, reference=reference
        )
        self._keep(state)
        return state, events

    async def cancel(self) -> list[Event]:
        state, events = flow.cancel(self._active())
        self._keep(state)
        return events
