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
    reference: str | None = None
    captcha_token: str | None = None
    captcha_answer: str | None = None


class Receipt(BaseModel):
    reference: str
    submitted_at: datetime
    simulated: bool


class Filed(BaseModel):
    reference: str
    scheme_id: str
    submitted_at: datetime


class Captcha(BaseModel):
    token: str
    image_url: str
    length: int


class CaptchaRejected(RuntimeError):
    def __init__(self, fresh: Captcha) -> None:
        super().__init__("The letters did not match.")
        self.fresh = fresh


class PortalAdapter(Protocol):
    async def submit(self, submission: Submission, now: datetime) -> Receipt: ...

    async def status(self, filed: Filed, now: datetime) -> Timeline: ...

    async def captcha(self, scheme_id: str) -> Captcha | None: ...
