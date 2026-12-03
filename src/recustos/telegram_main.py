import logging
import os
import sys

from recustos.bootstrap import create_agent
from recustos.presentation.telegram_bot import create_parser, run_telegram


def main() -> None:
    parser = create_parser()
    arguments = parser.parse_args()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        parser.error("Set TELEGRAM_BOT_TOKEN in the environment")
    if arguments.allowed_user_id is None or arguments.allowed_user_id <= 0:
        parser.error("Set TELEGRAM_ALLOWED_USER_ID to your numeric Telegram user ID")
    if not 0 < arguments.timeout < float("inf"):
        parser.error("--timeout must be a positive finite number")
    logging.basicConfig(
        level=logging.INFO if arguments.verbose else logging.WARNING,
        format="%(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        agent = create_agent(
            arguments.model, arguments.host, arguments.notes, arguments.timeout
        )
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    run_telegram(agent, token, arguments.allowed_user_id)


if __name__ == "__main__":
    main()
