from typing import Any

from pydantic import BaseModel


class Event(BaseModel):
    type: str
    payload: dict[str, Any]
