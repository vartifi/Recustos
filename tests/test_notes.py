from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from recustos.application.note_tools import NoteRepository, NoteTools
from recustos.domain.notes import Note, NoteReadError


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
