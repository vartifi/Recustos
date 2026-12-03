from datetime import datetime

from pydantic import BaseModel


class Note(BaseModel):
    path: str
    title: str
    content: str
    modified_at: datetime


class NoteReadError(Exception):
    pass


class NoteMatch(BaseModel):
    path: str
    title: str
    excerpt: str
