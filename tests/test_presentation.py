import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest
from httpx import ReadTimeout
from telegram import Chat, Message, Update, User
from telegram.ext import MessageHandler

from recustos.application.agent import ChatModel, NoteAgent
from recustos.application.tools.notes import NoteTools
from recustos.domain.notes import NoteReadError
from recustos.infrastucture import markdown_notes
from recustos.presentation.cli import run_cli
from recustos.presentation.telegram_bot import run_telegram


@pytest.fixture
def agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> NoteAgent:
    monkeypatch.setattr(markdown_notes, "DATA_ROOT", tmp_path)
    (tmp_path / "VAULT.md").write_text(
        "## Deadlines sources\n- `tasks.md` — задачи", encoding="utf-8"
    )
    today = datetime.now().astimezone().date()
    (tmp_path / "tasks.md").write_text(
        f"## Course\n- [ ] Lab - {today:%d.%m.%Y}\n"
        f"- [ ] Old - {today - timedelta(days=1):%d.%m.%Y}\n"
        f"- [x] Done - {today:%d.%m.%Y}\n- [ ] Unknown",
        encoding="utf-8",
    )
    model = Mock(spec=ChatModel)
    model.chat.return_value = {
        "role": "assistant",
        "tool_calls": [
            {"function": {"name": "get_upcoming_notify_tasks", "arguments": {}}}
        ],
    }
    return NoteAgent(model, NoteTools(markdown_notes.MarkdownNoteRepository(tmp_path)))


def telegram_handler(agent: NoteAgent) -> MessageHandler:
    with patch("recustos.presentation.telegram_bot.Application") as factory:
        application = Mock()
        builder = factory.builder.return_value
        builder.token.return_value = builder
        builder.concurrent_updates.return_value = builder
        builder.build.return_value = application
        run_telegram(agent, "test-token", allowed_user_id=42)
    return application.add_handler.call_args_list[1].args[0]


@pytest.mark.parametrize("empty", [False, True])
def test_cli_and_telegram_show_same_deadlines(
    agent: NoteAgent, tmp_path: Path, capsys: pytest.CaptureFixture[str], empty: bool
) -> None:
    if empty:
        (tmp_path / "tasks.md").write_text("", encoding="utf-8")
    assert run_cli(agent, "Какие текущие дедлайны?") == 0
    output = capsys.readouterr().out.strip()
    message = Mock(text="Какие текущие дедлайны?")
    message.chat.send_action = AsyncMock()
    message.reply_text = AsyncMock()

    asyncio.run(
        telegram_handler(agent).callback(Mock(effective_message=message), Mock())
    )

    assert message.reply_text.await_args.args[0] == output
    if empty:
        assert output == "Подходящих задач нет."
    else:
        assert "Course — Lab" in output
        assert "Источник: tasks.md" in output
        assert "сегодня" in output
        assert "Old" not in output
        assert "Done" not in output
        assert "Unknown" not in output


@pytest.mark.parametrize(
    "error, expected",
    [
        (ConnectionError("offline"), "подключиться к DeepSeek"),
        (ReadTimeout("slow"), "не ответила за отведённое время"),
        (NoteReadError("Note not found: tasks.md"), "Note not found: tasks.md"),
    ],
)
def test_cli_and_telegram_show_same_request_errors(
    error: Exception, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    agent = Mock(spec=NoteAgent)
    agent.run.side_effect = error
    assert run_cli(agent, "Дедлайны") == 1
    output = capsys.readouterr().err.strip()
    message = Mock(text="Дедлайны")
    message.chat.send_action = AsyncMock()
    message.reply_text = AsyncMock()

    asyncio.run(
        telegram_handler(agent).callback(Mock(effective_message=message), Mock())
    )

    assert expected in output
    assert message.reply_text.await_args.args[0] == output


@pytest.mark.parametrize(
    "user_id, chat_type, allowed",
    [(42, "private", True), (99, "private", False), (42, "group", False)],
)
def test_telegram_only_accepts_owner_in_private_chat(
    user_id: int, chat_type: str, allowed: bool
) -> None:
    update = Update(
        update_id=1,
        message=Message(
            message_id=1,
            date=datetime.now().astimezone(),
            chat=Chat(id=1, type=chat_type),
            from_user=User(id=user_id, first_name="User", is_bot=False),
            text="Дедлайны",
        ),
    )

    assert bool(telegram_handler(Mock(spec=NoteAgent)).check_update(update)) is allowed


def test_cli_and_telegram_show_exact_source_content(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from recustos.domain.notes import Note

    agent = Mock(spec=NoteAgent)
    content = "| Название | Оценка |\n| --- | --- |\n| Северный ветер | 8/10 |"
    agent.run.return_value = [
        Note(
            path="library/reading.md",
            title="Reading",
            content=content,
            modified_at=datetime.now().astimezone(),
        )
    ]
    assert run_cli(agent, "Покажи таблицу") == 0
    output = capsys.readouterr().out.strip()
    message = Mock(text="Покажи таблицу")
    message.chat.send_action = AsyncMock()
    message.reply_text = AsyncMock()

    asyncio.run(
        telegram_handler(agent).callback(Mock(effective_message=message), Mock())
    )

    assert message.reply_text.await_args.args[0] == output
    assert content in output
    assert "Источник: library/reading.md" in output
