import argparse
import asyncio
import logging
import os
from pathlib import Path

from httpx import HTTPError
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from recustos.application.agent import NoteAgent
from recustos.domain.notes import NoteReadError
from recustos.presentation.errors import render_error
from recustos.presentation.tools.answer import render_answer

logger = logging.getLogger(__name__)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recustos-tg", description="Telegram notes bot"
    )
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--host", default="https://api.deepseek.com")
    parser.add_argument("--notes", type=Path)
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Timeout of each DeepSeek request in seconds",
    )
    parser.add_argument(
        "--allowed-user-id", type=int, default=os.getenv("TELEGRAM_ALLOWED_USER_ID")
    )
    parser.add_argument("--verbose", action="store_true")
    return parser


def run_telegram(agent: NoteAgent, token: str, allowed_user_id: int) -> None:
    application = Application.builder().token(token).concurrent_updates(False).build()
    allowed = filters.User(user_id=allowed_user_id) & filters.ChatType.PRIVATE

    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_message is not None:
            await update.effective_message.reply_text(
                "Привет! Напиши вопрос о заметках. "
                "Каждый запрос обрабатывается отдельно."
            )

    async def handle_message(
        update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        message = update.effective_message
        if message is None or not message.text:
            return
        await message.chat.send_action(ChatAction.TYPING)
        try:
            response = await asyncio.to_thread(agent.run, message.text)
        except (
            ConnectionError,
            HTTPError,
            NoteReadError,
            ValueError,
            RuntimeError,
        ) as exc:
            logger.error("Agent request failed: %s", exc)
            await message.reply_text(render_error(exc), parse_mode=None)
            return
        answer = (
            render_answer(response).strip()
            or "Модель вернула пустой ответ. Попробуй уточнить запрос."
        )
        for offset in range(0, len(answer), 2000):
            await message.reply_text(answer[offset : offset + 2000], parse_mode=None)

    async def handle_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        logger.error("Telegram request failed: %s", type(context.error).__name__)

    application.add_handler(CommandHandler("start", start, filters=allowed))
    application.add_handler(
        MessageHandler(allowed & filters.TEXT & ~filters.COMMAND, handle_message)
    )
    application.add_error_handler(handle_error)
    application.run_polling(allowed_updates=["message"])
