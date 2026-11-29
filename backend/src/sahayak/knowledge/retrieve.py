import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from sahayak.agents.templates import Line

DOCS = Path(__file__).with_name("docs")
WORD = re.compile(r"[^\s\d.,!?।;:'\"()\[\]{}<>/-]+")


@dataclass(frozen=True)
class Section:
    scheme_id: str
    key: str
    keywords: frozenset[str]
    hi: str
    en: str

    @property
    def line(self) -> Line:
        return self.hi, self.en


def words(text: str) -> set[str]:
    return {w.casefold() for w in WORD.findall(text)}


def parse(scheme_id: str, text: str) -> list[Section]:
    sections = []
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        key, _, body = block.partition("\n")
        fields = dict(line.split(": ", 1) for line in body.strip().splitlines() if ": " in line)
        sections.append(
            Section(
                scheme_id=scheme_id,
                key=key.strip(),
                keywords=frozenset(words(fields["keywords"])),
                hi=fields["hi"],
                en=fields["en"],
            )
        )
    return sections


@cache
def load() -> dict[str, tuple[Section, ...]]:
    return {
        path.stem: tuple(parse(path.stem, path.read_text(encoding="utf-8")))
        for path in sorted(DOCS.glob("*.md"))
    }


def retrieve(scheme_id: str, question: str) -> Section | None:
    asked = words(question)
    scored = [(len(asked & s.keywords), s) for s in load().get(scheme_id, ())]
    best = max(scored, key=lambda pair: pair[0], default=(0, None))
    return best[1] if best[0] > 0 else None


def section(scheme_id: str, key: str) -> Section | None:
    return next((s for s in load().get(scheme_id, ()) if s.key == key), None)
