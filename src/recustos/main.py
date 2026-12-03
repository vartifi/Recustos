import logging
import sys

from recustos.bootstrap import create_agent
from recustos.presentation.cli import create_parser, run_cli


def main() -> None:
    parser = create_parser()
    arguments = parser.parse_args()
    if not 0 < arguments.timeout < float("inf"):
        parser.error("--timeout must be a positive finite number")
    logging.basicConfig(
        level=logging.INFO if arguments.verbose else logging.WARNING,
        format="%(message)s",
    )
    try:
        agent = create_agent(
            arguments.model, arguments.host, arguments.notes, arguments.timeout
        )
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    raise SystemExit(run_cli(agent, arguments.prompt, timeout=arguments.timeout))


if __name__ == "__main__":
    main()
