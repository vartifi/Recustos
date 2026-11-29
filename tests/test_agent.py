import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from recustos.application.agent import ChatModel, NoteAgent
from recustos.application.note_tools import NoteRepository, NoteTools
from recustos.domain.notes import Note, NoteListing, NoteReadError


@pytest.fixture
def model() -> Mock:
    return Mock(spec=ChatModel)


@pytest.fixture
def repository() -> Mock:
    return Mock(spec=NoteRepository)


@pytest.fixture
def agent(model: Mock, repository: Mock) -> NoteAgent:
    return NoteAgent(model=model, tools=NoteTools(repository))


def test_agent_returns_model_answer(agent: NoteAgent, model: Mock) -> None:
    model.chat.return_value = {"role": "assistant", "content": "Hello!"}

    assert agent.run("Hello") == "Hello!"
    assert model.chat.call_count == 1


def test_agent_executes_tools_and_returns_results_to_model(
    agent: NoteAgent, model: Mock, repository: Mock
) -> None:
    listing = NoteListing(path="", folders=[], notes=["python.md"])
    note = Note(
        path="python.md",
        title="python",
        content="Python notes",
        modified_at=datetime(2026, 11, 29, tzinfo=UTC),
    )
    repository.list_notes.return_value = listing
    repository.read.return_value = note
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "list_notes", "arguments": {}}},
            ],
        },
        {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "read_note", "arguments": {"path": "python.md"}}},
            ],
        },
        {"role": "assistant", "content": "Found Python notes in python.md"},
    ]

    result = agent.run("Find my Python notes")

    assert result == "Found Python notes in python.md"
    assert model.chat.call_count == 3
    repository.list_notes.assert_called_once_with("")
    repository.read.assert_called_once_with("python.md")
    messages = model.chat.call_args.args[0]
    tool_messages = [message for message in messages if message["role"] == "tool"]
    assert [message["tool_name"] for message in tool_messages] == [
        "list_notes",
        "read_note",
    ]
    assert json.loads(tool_messages[0]["content"]) == listing.model_dump(mode="json")
    assert json.loads(tool_messages[1]["content"]) == note.model_dump(mode="json")


def test_agent_returns_tool_error_to_model(
    agent: NoteAgent, model: Mock, repository: Mock
) -> None:
    repository.read.side_effect = NoteReadError("Note not found")
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "read_note",
                        "arguments": {"path": "missing.md"},
                    }
                },
            ],
        },
        {"role": "assistant", "content": "The requested note was not found"},
    ]

    assert agent.run("Read missing.md") == "The requested note was not found"
    messages = model.chat.call_args.args[0]
    tool_message = next(message for message in messages if message["role"] == "tool")
    assert json.loads(tool_message["content"]) == {"error": "Note not found"}


def test_agent_stops_at_step_limit(model: Mock, repository: Mock) -> None:
    agent = NoteAgent(model=model, tools=NoteTools(repository), max_steps=2)
    repository.list_notes.return_value = NoteListing(path="", folders=[], notes=[])
    model.chat.return_value = {
        "role": "assistant",
        "tool_calls": [{"function": {"name": "list_notes", "arguments": {}}}],
    }

    with pytest.raises(RuntimeError, match="step limit"):
        agent.run("Explore my notes")

    assert model.chat.call_count == 2
