import re
from datetime import date, datetime
from typing import Any

from recustos.application.ports import NoteRepository
from recustos.application.tools._shared import source_paths
from recustos.domain.notes import Note
from recustos.domain.notify import Notify

DATE = re.compile(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})(?!\d)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TASK = re.compile(r"^\s*[-*+]\s+\[([ xX])\]\s*(.*)$")


def get_notify_paths(repository: NoteRepository) -> list[str]:
    return source_paths(repository, "Deadlines sources")


def _parse(note: Note) -> list[Notify]:
    section = ""
    fenced = False
    result = []
    for number, line in enumerate(note.content.splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        task = TASK.match(line)
        heading = re.match(r"^\s*#{1,6}\s+(.+)", line)
        if heading or (line.strip().endswith(":") and not task):
            section = (heading.group(1) if heading else line).strip(" :#")
            continue
        if not task or task.group(1).lower() == "x":
            continue
        text = task.group(2).strip()
        if not text:
            continue
        label = LINK.sub(r"\1", text)
        dates = list(DATE.finditer(label))
        deadline = None
        if dates:
            day, month, year = map(int, dates[-1].groups())
            year = year + 2000 if year < 100 else year
            try:
                deadline = date(year, month, day)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid deadline date in {note.path}:{number}"
                ) from exc
        title = " ".join(DATE.sub("", label).split()).rstrip(" -–—")
        result.append(
            Notify(
                deadline=deadline,
                title=f"{section} — {title}" if section else title,
                source=note.path,
                completed=False,
            )
        )
    return result


def get_notify_tasks(repository: NoteRepository) -> list[Notify]:
    items = []
    for path in get_notify_paths(repository):
        items.extend(_parse(repository.read(path)))
    return items


def get_latest_notify_tasks(repository: NoteRepository) -> list[Notify]:
    dated = [item for item in get_notify_tasks(repository) if item.deadline is not None]
    dated.sort(
        key=lambda item: (item.deadline or date.min, item.source, item.title),
        reverse=True,
    )
    return dated[:10]


def get_upcoming_notify_tasks(repository: NoteRepository) -> list[Notify]:
    today = datetime.now().astimezone().date()
    upcoming = [
        item
        for item in get_notify_tasks(repository)
        if item.deadline is not None and item.deadline >= today
    ]
    upcoming.sort(key=lambda item: (item.deadline or date.max, item.source, item.title))
    return upcoming[:10]


def get_overdue_notify_tasks(repository: NoteRepository) -> list[Notify]:
    today = datetime.now().astimezone().date()
    overdue = [
        item
        for item in get_notify_tasks(repository)
        if item.deadline is not None and item.deadline < today
    ]
    overdue.sort(key=lambda item: (item.deadline or date.max, item.source, item.title))
    return overdue[:10]


DESCRIPTIONS = {
    "get_notify_paths": (
        "Получить только пути файлов задач Notify. Для вопроса, где лежат файлы."
    ),
    "get_notify_tasks": (
        "Получить все незавершённые задачи Notify, в том числе без срока: "
        "дату, название и источник. "
        "Файлы читает код."
    ),
    "get_latest_notify_tasks": (
        "Получить 10 незавершённых задач с самыми поздними датами: "
        "сначала будущие сроки, затем недавние прошлые. "
        "Используй для последних дедлайнов. Сортировку выполняет код."
    ),
    "get_upcoming_notify_tasks": (
        "Получить 10 ближайших незавершённых задач со сроком сегодня или позже, "
        "ближайшие первыми. Используй для текущих/ближайших дедлайнов. "
        "Просроченные задачи и задачи без даты не входят в результат."
    ),
    "get_overdue_notify_tasks": (
        "Получить 10 самых просроченных незавершённых задач: "
        "срок раньше сегодня, наиболее давние первыми. "
        "Используй по умолчанию для запроса о дедлайнах без уточнения. "
        "Дату и просрочку вычисляет код."
    ),
}

DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    }
    for name, description in DESCRIPTIONS.items()
]
