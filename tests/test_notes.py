from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from recustos.application.note_tools import NoteRepository, NoteTools
from recustos.domain.notes import Note, NoteListing, NoteMatch, NoteReadError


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
def test_list_notes_returns_listing(path: str) -> None:
    expected = NoteListing(path=path, folders=["Programming/Python"], notes=[])
    repository = Mock(spec=NoteRepository)
    repository.list_notes.return_value = expected
    tools = NoteTools(repository)

    result = tools.list_notes(path)

    assert result == expected
    repository.list_notes.assert_called_once_with(path)


def test_list_notes_propagates_error() -> None:
    repository = Mock(spec=NoteRepository)
    repository.list_notes.side_effect = NoteReadError("Cannot list notes")
    tools = NoteTools(repository)

    with pytest.raises(NoteReadError, match="Cannot list notes"):
        tools.list_notes("missing")


def test_search_notes_recursively_and_limit_results() -> None:
    repository = Mock(spec=NoteRepository)
    repository.list_notes.side_effect = [
        NoteListing(path="", folders=["Programming"], notes=[]),
        NoteListing(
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
    repository.list_notes.assert_any_call("")
    repository.list_notes.assert_any_call("Programming")


def test_search_notes_returns_no_matches() -> None:
    repository = Mock(spec=NoteRepository)
    repository.list_notes.return_value = NoteListing(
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
    repository.list_notes.assert_called_once_with("Programming")


def test_search_notes_propagates_error() -> None:
    repository = Mock(spec=NoteRepository)
    repository.list_notes.side_effect = NoteReadError("Cannot list notes")
    tools = NoteTools(repository)

    with pytest.raises(NoteReadError, match="Cannot list notes"):
        tools.search_notes("Python", path="missing")
