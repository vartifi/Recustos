import json
from datetime import UTC, date, datetime
from unittest.mock import Mock, patch

import pytest

from recustos.application.agent import ChatModel, NoteAgent
from recustos.application.ports import NoteRepository
from recustos.application.tools.notes import NoteTools
from recustos.domain.folders import Folder
from recustos.domain.notes import Note, NoteReadError
from recustos.domain.notify import Notify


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


def test_agent_calls_date_and_time_tools(agent: NoteAgent, model: Mock) -> None:
    now = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "get_current_date", "arguments": {}}},
                {"function": {"name": "get_current_time", "arguments": {}}},
            ],
        },
        {"role": "assistant", "content": "Сейчас 29 ноября, 12:00 UTC"},
    ]

    with patch("recustos.application.tools.time.datetime") as clock:
        clock.now.return_value.astimezone.return_value = now
        result = agent.run("Какие сейчас дата и время?")

    assert result == "Сейчас 29 ноября, 12:00 UTC"
    assert clock.now.call_count == 2
    messages, definitions = model.chat.call_args.args
    assert "2026-11-29" not in messages[0]["content"]
    tool_messages = [message for message in messages if message["role"] == "tool"]
    assert json.loads(tool_messages[0]["content"]) == {
        "date": "2026-11-29",
        "timezone": "UTC",
        "utc_offset": "+0000",
    }
    assert json.loads(tool_messages[1]["content"]) == {
        "datetime": "2026-11-29T12:00:00+00:00",
        "timezone": "UTC",
    }
    assert {"get_current_date", "get_current_time"}.issubset(
        {tool["name"] for tool in definitions}
    )


def test_agent_executes_tools_and_returns_results_to_model(
    agent: NoteAgent, model: Mock, repository: Mock
) -> None:
    folder = Folder(path="", folders=[], notes=["python.md"])
    note = Note(
        path="python.md",
        title="python",
        content="Python notes",
        modified_at=datetime(2026, 11, 29, tzinfo=UTC),
    )
    repository.get_folder.return_value = folder
    repository.read.return_value = note
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "get_folder", "arguments": {}}},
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
    repository.get_folder.assert_called_once_with("")
    repository.read.assert_called_once_with("python.md")
    messages = model.chat.call_args.args[0]
    tool_messages = [message for message in messages if message["role"] == "tool"]
    assert [message["tool_name"] for message in tool_messages] == [
        "get_folder",
        "read_note",
    ]
    assert json.loads(tool_messages[0]["content"]) == folder.model_dump(mode="json")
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
    repository.get_folder.return_value = Folder(path="", folders=[], notes=[])
    model.chat.return_value = {
        "role": "assistant",
        "tool_calls": [{"function": {"name": "get_folder", "arguments": {}}}],
    }

    with pytest.raises(RuntimeError, match="step limit"):
        agent.run("Explore my notes")

    assert model.chat.call_count == 2


def test_agent_rejects_empty_model_response(agent: NoteAgent, model: Mock) -> None:
    model.chat.return_value = {"role": "assistant", "content": ""}

    with pytest.raises(RuntimeError, match="no answer and no tool calls"):
        agent.run("Find my notes")


@pytest.mark.parametrize("empty", [False, True])
@pytest.mark.parametrize(
    "tool",
    [
        "get_notify_tasks",
        "get_latest_notify_tasks",
        "get_upcoming_notify_tasks",
        "get_overdue_notify_tasks",
    ],
)
def test_agent_returns_deadline_data_without_model_rewriting(
    agent: NoteAgent, model: Mock, empty: bool, tool: str
) -> None:
    items = [
        Notify(
            deadline=date(2026, 12, 2),
            title="Lab",
            source="deadlines.md",
            completed=False,
        )
    ]
    if empty:
        items = []
    agent.functions[tool] = Mock(return_value=items)
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [{"function": {"name": tool, "arguments": {}}}],
        },
        {"role": "assistant", "content": "Invented task and date"},
    ]

    assert agent.run("Current deadlines") == items
    assert model.chat.call_count == 1


def test_deadline_failure_does_not_go_back_to_model(
    agent: NoteAgent, model: Mock
) -> None:
    agent.functions["get_latest_notify_tasks"] = Mock(
        side_effect=NoteReadError("Missing source")
    )
    model.chat.return_value = {
        "role": "assistant",
        "tool_calls": [
            {"function": {"name": "get_latest_notify_tasks", "arguments": {}}}
        ],
    }

    with pytest.raises(RuntimeError, match="Missing source"):
        agent.run("Current deadlines")

    assert model.chat.call_count == 1


@pytest.mark.parametrize("tool", ["get_material", "get_table"])
@pytest.mark.parametrize("empty", [False, True])
def test_agent_returns_source_text_without_model_rewriting(
    agent: NoteAgent, model: Mock, tool: str, empty: bool
) -> None:
    note = Note(
        path="source.md",
        title="Source",
        content="| Name | Score |\n| Northern wind | 8/10 |",
        modified_at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    items = [] if empty else [note]
    agent.functions[tool] = Mock(return_value=items)
    model.chat.side_effect = [
        {
            "role": "assistant",
            "tool_calls": [{"function": {"name": tool, "arguments": {}}}],
        },
        {"role": "assistant", "content": "Invented content"},
    ]

    result = agent.run("Show my materials or table")

    if empty:
        assert result == (
            "Материалы не найдены." if tool == "get_material" else "Таблицы не найдены."
        )
    else:
        assert result == items
    assert model.chat.call_count == 1


@pytest.mark.parametrize("tool", ["get_material", "get_table"])
def test_source_failure_is_not_rewritten_by_model(
    agent: NoteAgent, model: Mock, tool: str
) -> None:
    agent.functions[tool] = Mock(side_effect=NoteReadError("Missing source"))
    model.chat.return_value = {
        "role": "assistant",
        "tool_calls": [{"function": {"name": tool, "arguments": {}}}],
    }
    with pytest.raises(RuntimeError, match="Missing source"):
        agent.run("Show my sources")
    assert model.chat.call_count == 1
