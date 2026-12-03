import re
from pathlib import PurePosixPath

from recustos.application.ports import NoteRepository
from recustos.domain.notes import Note


def source_paths(repository: NoteRepository, section: str) -> list[str]:
    vault = repository.read("VAULT.md")
    heading = re.search(
        rf"^#{{2,6}} {re.escape(section)}[ \t]*\r?\n", vault.content, re.MULTILINE
    )
    if heading is None:
        raise ValueError(f"VAULT.md must contain a '{section}' section")
    content = vault.content[heading.end() :].split("\n#", 1)[0]
    paths = re.findall(r"^- `([^`\n]+)`", content, re.MULTILINE)
    result = []
    for path in dict.fromkeys(paths):
        relative = PurePosixPath(path)
        if (
            relative.is_absolute()
            or any(part.startswith(".") for part in relative.parts)
            or relative.suffix.lower() != ".md"
        ):
            raise ValueError(
                "Source paths in VAULT.md must be relative Markdown paths "
                "inside the notes root"
            )
        result.append(relative.as_posix())
    return result


def source_notes(
    repository: NoteRepository, section: str, path: str = ""
) -> list[Note]:
    paths = source_paths(repository, section)
    if path:
        if path not in paths:
            raise ValueError(f"Source is not configured in '{section}': {path}")
        paths = [path]
    return [repository.read(source) for source in paths]
