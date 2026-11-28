import json

from sahayak.agents.llm import LanguageModelUnavailable, Message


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
