"""Opening an application from the conversation, on the same path as `POST /application`."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.dialog.events import Event
from sahayak.eligibility.engine import profile_from_facts
from sahayak.forms import flow
from sahayak.forms.flow import FlowError
from sahayak.forms.start import check_rules, open_application_for


class Applications(Protocol):
    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], applicant_name: str
    ) -> list[Event]: ...


@dataclass
class DbApplications:
    """The turn's database session: the checkpoint commits the application with the turn."""

    session: AsyncSession
    conversation_id: str
    user_id: str

    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], applicant_name: str
    ) -> list[Event]:
        _, _, events = await open_application_for(
            self.session,
            conversation_id=self.conversation_id,
            user_id=self.user_id,
            applicant_name=applicant_name,
            confirmed=confirmed,
            scheme_id=scheme_id,
        )
        return events


@dataclass
class MemoryApplications:
    """Applications held in memory: the default for a context, and the fake in tests."""

    started: list[str] = field(default_factory=list)

    async def start(
        self, scheme_id: str, confirmed: Mapping[str, object], applicant_name: str
    ) -> list[Event]:
        check_rules(scheme_id, confirmed)
        if self.started:
            raise FlowError(409, "An application is already open.", "एक आवेदन पहले से खुला है।")
        profile = profile_from_facts(confirmed).model_dump(mode="json", exclude_none=True)
        _, events = flow.open_application(scheme_id, profile, applicant_name)
        self.started.append(scheme_id)
        return events
