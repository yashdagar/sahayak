from typing import cast

from sahayak.dialog.understanding import (
    Command,
    DialogView,
    Extraction,
    Reply,
    UnderstandingUnavailable,
)
from sahayak.eligibility.schemes import Field


def meaning(
    *,
    reply: Reply | None = None,
    command: Command | None = None,
    unknown: tuple[Field, ...] = (),
    **facts: object,
) -> Extraction:
    return Extraction(
        facts=cast(dict[Field, object], facts),
        unknown=set(unknown),
        reply=reply,
        command=command,
    )


YES = meaning(reply=Reply.yes)
NO = meaning(reply=Reply.no)
NOTHING = meaning()


class ScriptedUnderstander:
    def __init__(self, script: dict[str, Extraction]) -> None:
        self.script = script
        self.views: list[DialogView] = []

    async def understand(self, text: str, view: DialogView) -> Extraction:
        self.views.append(view)
        if text not in self.script:
            raise UnderstandingUnavailable(f"No scripted meaning for {text!r}")
        return self.script[text]
