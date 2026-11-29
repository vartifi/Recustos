from datetime import UTC, datetime
from pathlib import Path

from recustos.domain.notes import Note, NoteReadError


class MarkdownNoteRepository:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("Notes root must be a directory")

    def read(self, path: str) -> Note:
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise NoteReadError("Use a relative path inside the notes directory")
        if relative.suffix.lower() != ".md":
            raise NoteReadError("Only .md files can be read")

        file = (self.root / relative).resolve()
        if not file.is_relative_to(self.root):
            raise NoteReadError("The file is outside the notes directory")

        try:
            content = file.read_text(encoding="utf-8")
            modified_at = file.stat().st_mtime
        except FileNotFoundError as exc:
            raise NoteReadError(f"Note not found: {path}") from exc
        except UnicodeDecodeError as exc:
            raise NoteReadError(f"Note must be encoded as UTF-8: {path}") from exc
        except OSError as exc:
            raise NoteReadError(f"Cannot read note '{path}': {exc.strerror}") from exc

        return Note(
            path=relative.as_posix(),
            title=file.stem,
            content=content,
            modified_at=datetime.fromtimestamp(modified_at, tz=UTC),
        )
