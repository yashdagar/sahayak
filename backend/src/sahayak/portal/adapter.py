from datetime import datetime
from typing import Protocol

from pydantic import BaseModel


class PortalUnavailable(RuntimeError):
    pass


class Step(BaseModel):
    key: str
    label_en: str
    label_hi: str
    at: datetime | None
    done: bool


class Timeline(BaseModel):
    reference: str
    simulated: bool
    current: str
    steps: list[Step]

    @property
    def reached(self) -> set[str]:
        return {s.key for s in self.steps if s.done}


class Submission(BaseModel):
    scheme_id: str
    form_hash: str
    values: dict[str, str]


class Receipt(BaseModel):
    reference: str
    submitted_at: datetime
    simulated: bool


class Filed(BaseModel):
    reference: str
    scheme_id: str
    submitted_at: datetime


class Captcha(BaseModel):
    image_url: str
    length: int


class PortalAdapter(Protocol):
    async def submit(self, submission: Submission, now: datetime) -> Receipt: ...

    async def status(self, filed: Filed, now: datetime) -> Timeline: ...

    async def captcha(self) -> Captcha | None: ...
