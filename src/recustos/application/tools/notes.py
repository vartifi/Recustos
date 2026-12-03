from typing import Any

from recustos.application.ports import NoteRepository
from recustos.domain.folders import Folder
from recustos.domain.notes import Note, NoteMatch


class NoteTools:
    def __init__(self, repository: NoteRepository) -> None:
        self.repository = repository

    def read_note(self, path: str) -> Note:
        return self.repository.read(path)

    def get_folder(self, path: str = "") -> Folder:
        return self.repository.get_folder(path)

    def search_notes(
        self, query: str, path: str = "", limit: int = 20
    ) -> list[NoteMatch]:
        query = query.strip().casefold()
        if not query:
            raise ValueError("Search query must not be empty")
        if not 1 <= limit <= 100:
            raise ValueError("Search limit must be between 1 and 100")

        matches = []
        folders = [path]
        while folders:
            folder = self.repository.get_folder(folders.pop())
            folders.extend(reversed(folder.folders))
            for note_path in folder.notes:
                if note_path.rsplit("/", 1)[-1].casefold() == "vault.md":
                    continue
                note = self.repository.read(note_path)
                if (
                    query not in note.path.casefold()
                    and query not in note.content.casefold()
                ):
                    continue
                excerpt = next(
                    (
                        line
                        for line in note.content.splitlines()
                        if query in line.casefold()
                    ),
                    note.content,
                )
                matches.append(
                    NoteMatch(path=note.path, title=note.title, excerpt=excerpt[:240])
                )
                if len(matches) == limit:
                    return matches
        return matches

    def definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "read_note",
                "description": (
                    "Read the full original Markdown at an exact path returned by "
                    "get_folder, search_notes or get_notify_paths."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "get_folder",
                "description": (
                    "List immediate folders and .md files inside the notes root. "
                    "Use path='' to list the root. "
                    "Use returned relative paths for navigation and reading."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string", "default": ""}},
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "search_notes",
                "description": (
                    "Find .md notes by a case-insensitive phrase in their paths or "
                    "content. Recursively searches the selected folder inside the "
                    "notes root. Returns paths, titles and short excerpts."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "minLength": 1},
                        "path": {"type": "string", "default": ""},
                        "limit": {
                            "type": "integer",
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                        },
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
        ]
