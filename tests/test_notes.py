from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from recustos.application.ports import NoteRepository
from recustos.application.tools.notes import NoteTools
from recustos.domain.folders import Folder
from recustos.domain.notes import Note, NoteMatch, NoteReadError


def test_read_note_returns_note() -> None:
    expected = Note(
        path="note.md",
        title="note",
        content="# Note",
        modified_at=datetime(2026, 11, 29, tzinfo=UTC),
    )
    repository = Mock(spec=NoteRepository)
    repository.read.return_value = expected
    tools = NoteTools(repository)

    result = tools.read_note("note.md")

    assert result == expected
    repository.read.assert_called_once_with("note.md")


def test_read_note_propagates_error() -> None:
    repository = Mock(spec=NoteRepository)
    repository.read.side_effect = NoteReadError("Note not found")
    tools = NoteTools(repository)

    with pytest.raises(NoteReadError, match="Note not found"):
        tools.read_note("missing.md")


@pytest.mark.parametrize("path", ["", "Programming"])
def test_get_folder_returns_folder(path: str) -> None:
    expected = Folder(path=path, folders=["Programming/Python"], notes=[])
    repository = Mock(spec=NoteRepository)
    repository.get_folder.return_value = expected
    tools = NoteTools(repository)

    result = tools.get_folder(path)

    assert result == expected
    repository.get_folder.assert_called_once_with(path)


def test_get_folder_propagates_error() -> None:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.side_effect = NoteReadError("Cannot list notes")
    tools = NoteTools(repository)

    with pytest.raises(NoteReadError, match="Cannot list notes"):
        tools.get_folder("missing")


def test_search_notes_recursively_and_limit_results() -> None:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.side_effect = [
        Folder(path="", folders=["Programming"], notes=[]),
        Folder(
            path="Programming",
            folders=[],
            notes=[
                "Programming/intro.md",
                "Programming/python.md",
                "Programming/last.md",
            ],
        ),
    ]
    repository.read.side_effect = [
        Note(
            path="Programming/intro.md",
            title="intro",
            content="# Introduction\nLearn PYTHON",
            modified_at=datetime(2026, 11, 29, tzinfo=UTC),
        ),
        Note(
            path="Programming/python.md",
            title="python",
            content="Language notes",
            modified_at=datetime(2026, 11, 29, tzinfo=UTC),
        ),
    ]
    tools = NoteTools(repository)

    result = tools.search_notes("Python", limit=2)

    assert result == [
        NoteMatch(path="Programming/intro.md", title="intro", excerpt="Learn PYTHON"),
        NoteMatch(
            path="Programming/python.md", title="python", excerpt="Language notes"
        ),
    ]
    assert repository.read.call_count == 2
    repository.get_folder.assert_any_call("")
    repository.get_folder.assert_any_call("Programming")


def test_search_notes_returns_no_matches() -> None:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.return_value = Folder(
        path="Programming", folders=[], notes=["Programming/go.md"]
    )
    repository.read.return_value = Note(
        path="Programming/go.md",
        title="go",
        content="Go routines",
        modified_at=datetime(2026, 11, 29, tzinfo=UTC),
    )
    tools = NoteTools(repository)

    assert tools.search_notes("Python", path="Programming") == []
    repository.get_folder.assert_called_once_with("Programming")


def test_search_notes_propagates_error() -> None:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.side_effect = NoteReadError("Cannot list notes")
    tools = NoteTools(repository)

    with pytest.raises(NoteReadError, match="Cannot list notes"):
        tools.search_notes("Python", path="missing")


def test_search_notes_excludes_vault_instructions() -> None:
    repository = Mock(spec=NoteRepository)
    repository.get_folder.return_value = Folder(path="", folders=[], notes=["VAULT.md"])
    tools = NoteTools(repository)

    assert tools.search_notes("дедлайн") == []
    repository.read.assert_not_called()
