from typing import Any

from recustos.application.ports import NoteRepository
from recustos.application.tools._shared import source_notes
from recustos.domain.notes import Note

DEFINITION: dict[str, Any] = {
    "type": "function",
    "name": "get_material",
    "description": (
        "Получить содержимое материалов: книг, учебников, статей и конспектов. "
        "Приложение само читает файлы и выводит их содержимое без пересказа. "
        "Для конкретной темы передай path — точный путь из раздела "
        "'Material sources' VAULT.md. Без path будут показаны все источники категории."
    ),
    "parameters": {
        "type": "object",
        "properties": {"path": {"type": "string", "default": ""}},
        "additionalProperties": False,
    },
}


def get_material(repository: NoteRepository, path: str = "") -> list[Note]:
    return source_notes(repository, "Material sources", path)
