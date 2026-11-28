import json
from typing import cast

from sahayak.agents.llm import LanguageModelUnavailable, Message
from sahayak.dialog.understanding import (
    Command,
    DialogView,
    Extraction,
    Name,
    Reply,
    UnderstandingUnavailable,
)
from sahayak.eligibility.schemes import Field


def meaning(
    *,
    reply: Reply | None = None,
    command: Command | None = None,
    unknown: tuple[Field, ...] = (),
    name: tuple[str, str] | None = None,
    **facts: object,
) -> Extraction:
    return Extraction(
        facts=cast(dict[Field, object], facts),
        unknown=set(unknown),
        reply=reply,
        command=command,
        name=Name(*name) if name else None,
    )


YES = meaning(reply=Reply.yes)
NO = meaning(reply=Reply.no)
NOTHING = meaning()
KAMLA_NAME = meaning(name=("कमला देवी", "Kamla Devi"))


class ScriptedUnderstander:
    def __init__(self, script: dict[str, Extraction]) -> None:
        self.script = script
        self.views: list[DialogView] = []

    async def understand(self, text: str, view: DialogView) -> Extraction:
        self.views.append(view)
        if text not in self.script:
            raise UnderstandingUnavailable(f"No scripted meaning for {text!r}")
        return self.script[text]


def tool_call(tool: str, **args: object) -> str:
    return json.dumps({"tool": tool, **args}, ensure_ascii=False)


class ScriptedModel:
    def __init__(self, *replies: str | Exception, name: str = "scripted") -> None:
        self.name = name
        self.replies = list(replies)
        self.calls: list[list[Message]] = []
        self.schemas: list[dict[str, object] | None] = []

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        self.calls.append(list(messages))
        self.schemas.append(json_schema)
        if not self.replies:
            raise LanguageModelUnavailable(f"No scripted reply left for {self.name}")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
