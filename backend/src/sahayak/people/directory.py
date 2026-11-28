from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.agents.session import Person
from sahayak.auth.models import utcnow
from sahayak.people.models import PersonRow

CLOSED_APPLICATIONS = ("submitted", "cancelled")


@dataclass(frozen=True)
class OpenWork:
    person: Person
    scheme_id: str
    status: str


class PeopleDirectory(Protocol):
    async def people(self) -> list[Person]: ...

    async def save(self, person: Person) -> Person: ...

    async def open_work(self) -> OpenWork | None: ...


def person_of(row: PersonRow) -> Person:
    return Person(
        person_id=row.id,
        name_hi=row.display_name_hi,
        name_en=row.display_name_en,
        relation=row.relation,
        is_self=row.is_self,
        used=row.last_used_at is not None,
    )


@dataclass
class MemoryPeople:
    """People held in memory: the default for a context, and the fake in tests."""

    known: list[Person] = field(default_factory=list)
    work: OpenWork | None = None

    async def people(self) -> list[Person]:
        return [p.model_copy() for p in self.known]

    async def save(self, person: Person) -> Person:
        saved = person.model_copy(update={"used": True})
        if saved.person_id is None:
            saved.person_id = f"person-{len(self.known) + 1}"
            self.known.append(saved)
        else:
            self.known = [saved if p.person_id == saved.person_id else p for p in self.known]
        self.known.sort(key=lambda p: p.person_id != saved.person_id)
        return saved.model_copy()

    async def open_work(self) -> OpenWork | None:
        return self.work


class DbPeople:
    def __init__(self, session: AsyncSession, account_id: str) -> None:
        self.session = session
        self.account_id = account_id

    async def people(self) -> list[Person]:
        rows = await self.session.scalars(
            select(PersonRow)
            .where(PersonRow.account_id == self.account_id, PersonRow.archived_at.is_(None))
            .order_by(PersonRow.last_used_at.desc().nulls_last(), PersonRow.created_at)
        )
        return [person_of(r) for r in rows]

    async def save(self, person: Person) -> Person:
        row = None
        if person.person_id is not None:
            row = await self.session.get(PersonRow, person.person_id)
            if row is not None and row.account_id != self.account_id:
                row = None
        if row is None:
            row = PersonRow(account_id=self.account_id, is_self=False, relation=person.relation)
            self.session.add(row)
        row.display_name_hi = person.name_hi or row.display_name_hi
        row.display_name_en = person.name_en or row.display_name_en
        if not row.is_self:
            row.relation = person.relation
        row.last_used_at = utcnow()
        await self.session.flush()
        return person_of(row)

    async def open_work(self) -> OpenWork | None:
        from sahayak.dialog.models import Conversation
        from sahayak.forms.models import Application

        found = (
            await self.session.execute(
                select(PersonRow, Application.scheme_id, Application.status)
                .join(Conversation, Conversation.subject_person_id == PersonRow.id)
                .join(Application, Application.conversation_id == Conversation.id)
                .where(
                    PersonRow.account_id == self.account_id,
                    Application.status.not_in(CLOSED_APPLICATIONS),
                )
                .order_by(Application.updated_at.desc())
                .limit(1)
            )
        ).first()
        if found is None:
            return None
        row, scheme_id, status = found
        return OpenWork(person=person_of(row), scheme_id=scheme_id, status=status)
