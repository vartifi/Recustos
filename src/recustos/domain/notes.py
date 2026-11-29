from datetime import datetime

from pydantic import BaseModel


class Note(BaseModel):
    path: str
    title: str
    content: str
    modified_at: datetime


class NoteReadError(Exception):
    pass


class NoteListing(BaseModel):
    path: str
    folders: list[str]
    notes: list[str]


class NoteMatch(BaseModel):
    path: str
    title: str
    excerpt: str
