from datetime import date

from pydantic import BaseModel


class Notify(BaseModel):
    deadline: date | None
    title: str
    source: str
    completed: bool
