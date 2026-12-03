from datetime import UTC, datetime
from pathlib import Path

from recustos.domain.folders import Folder
from recustos.domain.notes import Note, NoteReadError

DATA_ROOT = Path(__file__).resolve().parents[3] / "data"


class MarkdownNoteRepository:
    def __init__(self, root: str | Path = DATA_ROOT) -> None:
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_relative_to(DATA_ROOT):
            raise ValueError("Notes root must be inside the project's data directory")
        if not self.root.is_dir():
            raise ValueError("Notes root must be a directory")

    def _resolve_path(self, path: str) -> Path:
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise NoteReadError("Use a relative path inside the notes directory")
        if any(part.startswith(".") for part in relative.parts):
            raise NoteReadError("Hidden paths are not available")

        file = (self.root / relative).resolve()
        if not file.is_relative_to(self.root):
            raise NoteReadError("The path is outside the notes directory")
        return file

    def get_folder(self, path: str = "") -> Folder:
        directory = self._resolve_path(path)
        try:
            entries = sorted(directory.iterdir())
        except OSError as exc:
            raise NoteReadError(f"Cannot list notes '{path}': {exc.strerror}") from exc

        folders = []
        notes = []
        for entry in entries:
            if entry.name.startswith(".") or entry.is_symlink():
                continue
            relative = entry.relative_to(self.root).as_posix()
            if entry.is_dir():
                folders.append(relative)
            elif entry.is_file() and entry.suffix.lower() == ".md":
                notes.append(relative)
        return Folder(
            path=""
            if directory == self.root
            else directory.relative_to(self.root).as_posix(),
            folders=folders,
            notes=notes,
        )

    def read(self, path: str) -> Note:
        file = self._resolve_path(path)
        if Path(path).suffix.lower() != ".md" or file.suffix.lower() != ".md":
            raise NoteReadError("Only .md files can be read")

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
            path=Path(path).as_posix(),
            title=file.stem,
            content=content,
            modified_at=datetime.fromtimestamp(modified_at, tz=UTC),
        )
