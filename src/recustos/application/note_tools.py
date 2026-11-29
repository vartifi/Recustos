from typing import Any, Protocol

from recustos.domain.notes import Note, NoteListing, NoteMatch


class NoteRepository(Protocol):
    def read(self, path: str) -> Note: ...

    def list_notes(self, path: str = "") -> NoteListing: ...


class NoteTools:
    def __init__(self, repository: NoteRepository) -> None:
        self.repository = repository

    def read_note(self, path: str) -> Note:
        return self.repository.read(path)

    def list_notes(self, path: str = "") -> NoteListing:
        return self.repository.list_notes(path)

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
            listing = self.repository.list_notes(folders.pop())
            folders.extend(reversed(listing.folders))
            for note_path in listing.notes:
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
                    "Read a .md file using a path returned by "
                    "list_notes or search_notes."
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
                "name": "list_notes",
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
