import logging
import sys

from recustos.application.agent import NoteAgent
from recustos.application.note_tools import NoteTools
from recustos.infrastucture.markdown_notes import DATA_ROOT, MarkdownNoteRepository
from recustos.infrastucture.ollama_model import OllamaModel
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
        repository = MarkdownNoteRepository(arguments.notes or DATA_ROOT)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    agent = NoteAgent(
        model=OllamaModel(
            model=arguments.model, host=arguments.host, timeout=arguments.timeout
        ),
        tools=NoteTools(repository),
    )
    raise SystemExit(run_cli(agent, arguments.prompt, timeout=arguments.timeout))


if __name__ == "__main__":
    main()
