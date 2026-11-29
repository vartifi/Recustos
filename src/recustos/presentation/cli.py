import argparse
import signal
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import FrameType
from typing import NoReturn

from httpx import HTTPError, TimeoutException
from ollama import ResponseError

from recustos.application.agent import NoteAgent
from recustos.domain.notes import NoteReadError


class AgentTimeoutError(RuntimeError):
    pass


def _raise_timeout(signum: int, frame: FrameType | None) -> NoReturn:
    raise AgentTimeoutError("Agent exceeded the total time limit")


@contextmanager
def _deadline(seconds: float) -> Iterator[None]:
    previous = signal.signal(signal.SIGALRM, _raise_timeout)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recustos", description="Ask about your notes"
    )
    parser.add_argument("prompt", nargs="?", help="Question to send to the agent")
    parser.add_argument(
        "--model", default="qwen2.5:3b", help="Local Ollama model (default: qwen2.5:3b)"
    )
    parser.add_argument(
        "--host", default="http://localhost:11434", help="Ollama server address"
    )
    parser.add_argument(
        "--notes", type=Path, help="Notes root inside the project's data"
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Total agent time limit in seconds (default: 120)",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Show model and tool steps"
    )
    return parser


def run_cli(agent: NoteAgent, prompt: str | None = None, timeout: float = 120.0) -> int:
    if prompt is None:
        try:
            prompt = input("You: ")
        except EOFError:
            return 0
        except KeyboardInterrupt:
            print(file=sys.stderr)
            return 130

    try:
        with _deadline(timeout):
            answer = agent.run(prompt)
    except AgentTimeoutError:
        print(
            f"Error: agent exceeded the total time limit of {timeout:g} seconds. "
            "Use --verbose to see the current step.",
            file=sys.stderr,
        )
        return 1
    except TimeoutException:
        print(
            "Error: Ollama did not respond before the request timed out. "
            "Check Ollama logs or increase --timeout (for example, --timeout 600).",
            file=sys.stderr,
        )
        return 1
    except ConnectionError:
        print(
            "Error: cannot connect to Ollama. Check that it is running.",
            file=sys.stderr,
        )
        return 1
    except (ResponseError, HTTPError, NoteReadError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130

    print(answer)
    return 0
