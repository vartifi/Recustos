from typing import Protocol

from recustos.domain.folders import Folder
from recustos.domain.notes import Note


class NoteRepository(Protocol):
    def read(self, path: str) -> Note: ...

    def get_folder(self, path: str = "") -> Folder: ...
