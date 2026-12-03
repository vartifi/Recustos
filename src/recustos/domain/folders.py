from pydantic import BaseModel


class Folder(BaseModel):
    path: str
    folders: list[str]
    notes: list[str]
