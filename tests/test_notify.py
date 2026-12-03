from collections.abc import Iterator
from datetime import UTC, date, datetime
from unittest.mock import Mock, patch

import pytest

from recustos.application.ports import NoteRepository
from recustos.application.tools.get_notify_tasks import (
    get_latest_notify_tasks,
    get_notify_tasks,
    get_overdue_notify_tasks,
    get_upcoming_notify_tasks,
)
from recustos.domain.folders import Folder
from recustos.domain.notes import Note
from recustos.presentation.tools.notify import render_answer

SOURCES = ("general.md", "semester.md", "old-a.md", "old-b.md")
VAULT = "## Deadlines sources\n" + "\n".join(f"- `{path}` — задачи" for path in SOURCES)


@pytest.fixture
def repository() -> Mock:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.return_value = Folder(path="", folders=[], notes=[])
    repository.read.side_effect = lambda path: Note(
        path=path,
        title=path,
        content=VAULT if path == "VAULT.md" else "",
        modified_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    return repository


def set_content(repository: Mock, content: str) -> None:
    repository.read.side_effect = lambda path: Note(
        path=path,
        title=path,
        content=VAULT if path == "VAULT.md" else content if path == SOURCES[1] else "",
        modified_at=datetime(2026, 11, 30, tzinfo=UTC),
    )


@pytest.fixture(autouse=True)
def clock() -> Iterator[None]:
    with patch("recustos.application.tools.get_notify_tasks.datetime") as clock:
        clock.now.return_value.astimezone.return_value = datetime(
            2026, 11, 30, 12, tzinfo=UTC
        )
        yield


def test_get_notify_tasks_reads_all_files_and_returns_dates_titles(
    repository: Mock,
) -> None:
    set_content(
        repository,
        "## Statistics\n[Tasks](https://example.com/tasks)\n"
        "- [ ] [Lab3](https://example.com/lab3) - 25.11.26 - 02.12.26\n"
        "- [ ] Lab4 - 03.12.26\n- [X] Finished - 01.12.26\n"
        "- [ ] No date\n- [ ] \n```md\n- [ ] Example\n```",
    )

    items = get_notify_tasks(repository)

    assert repository.read.call_count == 5
    assert {call.args[0] for call in repository.read.call_args_list} == set(SOURCES) | {
        "VAULT.md"
    }
    assert len(items) == 3
    assert items[0].deadline == date(2026, 12, 2)
    assert items[0].title == "Statistics — Lab3"
    assert items[0].source == SOURCES[1]
    assert items[2].deadline is None


def test_latest_returns_ten_latest_dated_unfinished_tasks(repository: Mock) -> None:
    content = "\n".join(f"- [ ] Task {day} - {day:02}.12.26" for day in range(1, 13))
    set_content(repository, content + "\n- [x] Completed - 31.12.26\n- [ ] Undated")

    items = get_latest_notify_tasks(repository)

    assert len(items) == 10
    assert [item.deadline for item in items] == [
        date(2026, 12, day) for day in range(12, 2, -1)
    ]


def test_overdue_returns_ten_oldest_unfinished_tasks(repository: Mock) -> None:
    content = "\n".join(
        f"- [ ] Task {day} - {day:02}.11.26" for day in range(12, 0, -1)
    )
    set_content(repository, content + "\n- [x] Completed - 01.10.26\n- [ ] Undated")

    items = get_overdue_notify_tasks(repository)

    assert len(items) == 10
    assert [item.deadline for item in items] == [
        date(2026, 11, day) for day in range(1, 11)
    ]


def test_today_future_and_unknown_dates_are_not_overdue(repository: Mock) -> None:
    set_content(
        repository,
        "- [ ] Today - 30.11.26\n- [ ] Future - 01.12.26\n- [ ] Unknown - 12 декабря",
    )

    assert get_overdue_notify_tasks(repository) == []


def test_upcoming_returns_ten_nearest_unfinished_tasks(repository: Mock) -> None:
    content = "\n".join(
        f"- [ ] Task {day} - {day:02}.12.26" for day in range(12, 0, -1)
    )
    set_content(
        repository,
        content + "\n- [ ] Today - 30.11.26\n- [ ] Overdue - 29.11.26"
        "\n- [x] Completed - 30.11.26\n- [ ] Unknown - 12 декабря",
    )

    items = get_upcoming_notify_tasks(repository)

    assert [item.deadline for item in items] == [date(2026, 11, 30)] + [
        date(2026, 12, day) for day in range(1, 10)
    ]


def test_completed_tasks_do_not_break_reading_unfinished_tasks(
    repository: Mock,
) -> None:
    set_content(
        repository,
        "## Course\n- [x] Old task - 31.11.26\n* [ ] Review:\n- [ ] Lab - 01.12.26",
    )

    items = get_notify_tasks(repository)

    assert [item.title for item in items] == ["Course — Review:", "Course — Lab"]


def test_invalid_date_is_reported_instead_of_guessed(repository: Mock) -> None:
    set_content(repository, "- [ ] Task - 31.11.26")

    with pytest.raises(ValueError, match="Invalid deadline date"):
        get_notify_tasks(repository)


def test_deadline_answer_is_rendered_from_records(repository: Mock) -> None:
    set_content(repository, "## ML\n- [ ] Lab - 29.11.26")
    items = get_overdue_notify_tasks(repository)

    with patch("recustos.presentation.tools.notify.datetime") as clock:
        clock.now.return_value.astimezone.return_value = datetime(2026, 11, 30)
        answer = render_answer(items)

    assert "ML — Lab" in answer
    assert "29.11.2026" in answer
    assert "просрочено на 1 дн." in answer
    assert SOURCES[1] in answer
