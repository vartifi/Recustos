from typing import Any, Protocol

from recustos.domain.notes import Note


class NoteRepository(Protocol):
    def read(self, path: str) -> Note: ...


class NoteTools:
    def __init__(self, repository: NoteRepository) -> None:
        self.repository = repository

    def read_note(self, path: str) -> Note:
        return self.repository.read(path)

    def definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "read_note",
                "description": "Read a Markdown file by its path relative to the root.",
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                    "additionalProperties": False,
                },
            }
        ]
