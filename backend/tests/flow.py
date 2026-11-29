"""Drive the live states turn by turn with a scripted model, the way the route does."""

import json
from typing import Any

from sahayak.agents.applications import MemoryApplications
from sahayak.agents.context import TurnContext
from sahayak.agents.flow import build_machine
from sahayak.agents.pipeline import TurnPipeline
from sahayak.agents.session import Person, Session, Stored
from sahayak.dialog.events import Event
from sahayak.memory.store import MemoryStore
from sahayak.people.directory import MemoryPeople, OpenWork
from sahayak.portal.adapter import PortalAdapter
from tests.scripted import ScriptedModel, tool_call

YES = tool_call("confirm", answer="yes")
NO = tool_call("confirm", answer="no")
UNCLEAR = tool_call("say", text_hi="माफ़ कीजिए, फिर से बताइए?", purpose="clarify")
KAMLA_NAME = tool_call(
    "record_facts",
    about="subject",
    facts={"full_name_hi": "कमला देवी", "full_name_en": "Kamla Devi"},
)


def facts(about: str = "subject", unknown: tuple[str, ...] = (), **values: object) -> str:
    return tool_call("record_facts", about=about, facts=values, unknown=list(unknown))


def intent(name: str, **extra: object) -> str:
    return tool_call("switch_intent", intent=name, **extra)


def correct(answer: str, **corrections: object) -> str:
    return tool_call("confirm", answer=answer, corrections=corrections)


def spoken(reply: str | None) -> str:
    """What a user would have said for a scripted reply: a yes is "haan", a no is "nahi"."""
    try:
        call = json.loads(reply or "")
    except json.JSONDecodeError:
        return "..."
    if call.get("tool") == "confirm":
        return "haan" if call.get("answer") == "yes" else "nahi"
    named = (call.get("facts") or {}).get("full_name_en")
    return f"mera naam {named} hai" if named else "..."


class Talk:
    def __init__(self, people: list[Person] | None = None, work: OpenWork | None = None) -> None:
        self.model = ScriptedModel()
        self.machine = build_machine()
        self.people = MemoryPeople(
            known=people if people is not None else [Person(person_id="me", name_en="Kamla Devi")],
            work=work,
        )
        self.applications = MemoryApplications()
        self.portal: PortalAdapter | None = None
        self.collect_documents = False
        self.memory_store: MemoryStore | None = None
        self.stored = Stored(state=self.machine.initial)
        self.events: list[Event] = []
        self.all_events: list[Event] = []

    def context(self, text: str | None) -> TurnContext:
        restored = Stored.model_validate(self.stored.model_dump(mode="json"))
        return TurnContext(
            conversation_id="c1",
            user_id="u1",
            user_text=text,
            memory=restored.memory,
            session=restored.session,
            people=self.people,
            applications=self.applications,
            portal=self.portal,
            collect_documents=self.collect_documents,
            memory_store=self.memory_store,
        )

    def keep(self, state: str, ctx: TurnContext) -> list[Event]:
        self.stored = Stored(state=state, session=ctx.session, memory=ctx.memory)
        self.events = ctx.events
        self.all_events += ctx.events
        return ctx.events

    async def start(self) -> list[Event]:
        ctx = self.context(None)
        result = await self.machine.run(None, ctx)
        return self.keep(result.state, ctx)

    async def turn(self, reply: str | None, text: str | None = None, **kw: Any) -> list[Event]:
        if reply is not None:
            self.model.replies.append(reply)
        if text is None:
            text = spoken(reply)
        ctx = self.context(text)
        if self.stored.closed:
            result = await self.machine.run(self.stored.state, ctx)
        else:
            result = await TurnPipeline(self.machine, self.model).run(self.stored.state, ctx, **kw)
        return self.keep(result.state, ctx)

    async def tap(self, **action: Any) -> list[Event]:
        """A button on the screen: the tap channel, never the model."""
        ctx = self.context("")
        ctx.action = action
        result = await TurnPipeline(self.machine, self.model).run(self.stored.state, ctx)
        return self.keep(result.state, ctx)

    async def upload(self, record: object) -> list[Event]:
        ctx = self.context(None)
        ctx.scratch["document"] = record
        result = await self.machine.run(self.stored.state, ctx)
        return self.keep(result.state, ctx)

    async def talk(self, *replies: str) -> list[Event]:
        for reply in replies:
            await self.turn(reply)
        return self.events

    @property
    def state(self) -> str:
        return self.stored.state

    @property
    def session(self) -> Session:
        return self.stored.session

    def said(self, events: list[Event] | None = None) -> list[dict[str, Any]]:
        return [
            e.payload
            for e in (events if events is not None else self.events)
            if e.type == "agent.speaking"
        ]

    def memory_history(self) -> list[str]:
        return [turn["content"] for turn in self.stored.memory.get("history", [])]

    def last(self) -> dict[str, Any]:
        return self.said(self.all_events)[-1]

    def of_type(self, kind: str) -> list[Event]:
        return [e for e in self.all_events if e.type == kind]


async def named(**kw: Any) -> Talk:
    """Started, came for themselves, name confirmed: now at the welcome."""
    talk = Talk(**kw)
    await talk.start()
    await talk.talk(YES, KAMLA_NAME, YES)
    return talk
