from typing import Any

from recustos.application.ports import NoteRepository
from recustos.application.tools._shared import source_notes
from recustos.domain.notes import Note

DEFINITION: dict[str, Any] = {
    "type": "function",
    "name": "get_table",
    "description": (
        "Получить содержимое заметок с таблицами, включая личные оценки. "
        "Приложение само читает файлы и выводит их содержимое без пересказа. "
        "Для конкретной темы передай path — точный путь из раздела "
        "'Table sources' VAULT.md. Без path будут показаны все источники категории."
    ),
    "parameters": {
        "type": "object",
        "properties": {"path": {"type": "string", "default": ""}},
        "additionalProperties": False,
    },
}


def get_table(repository: NoteRepository, path: str = "") -> list[Note]:
    return source_notes(repository, "Table sources", path)
