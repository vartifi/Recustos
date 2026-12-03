from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from recustos.application.ports import NoteRepository
from recustos.application.tools.get_material import get_material
from recustos.application.tools.get_notify_tasks import get_notify_paths
from recustos.application.tools.get_table import get_table
from recustos.bootstrap import create_agent
from recustos.domain.notes import Note, NoteReadError
from recustos.infrastucture import markdown_notes


@pytest.mark.parametrize(
    "tool, section",
    [
        (get_material, "Material sources"),
        (get_table, "Table sources"),
    ],
)
def test_source_tools_use_only_current_vault_configuration(
    tool: Callable[[NoteRepository], list[Note]], section: str
) -> None:
    repository = Mock(spec=NoteRepository)
    vault = Note(
        path="VAULT.md",
        title="Vault",
        modified_at=datetime(2026, 12, 2, tzinfo=UTC),
        content=f"## {section}\n- `library/first.md` — источник\n"
        "- `library/first.md` — повтор\n## Other\n- `unrelated.md`",
    )
    first = vault.model_copy(
        update={"path": "library/first.md", "content": "# Source one"}
    )
    second = vault.model_copy(
        update={"path": "another folder/second.MD", "content": "# Source two"}
    )
    notes = {first.path: first, second.path: second}
    repository.read.side_effect = lambda path: (
        vault if path == "VAULT.md" else notes[path]
    )

    assert tool(repository) == [first]
    vault.content = f"## {section}\n- `another folder/second.MD` — новый источник"
    assert tool(repository) == [second]
    assert repository.read.call_count == 4
    repository.get_folder.assert_not_called()


@pytest.mark.parametrize(
    "path", ["../private.md", "/private.md", ".hidden/note.md", "file.txt"]
)
def test_source_paths_cannot_escape_or_expose_other_files(path: str) -> None:
    repository = Mock(spec=NoteRepository)
    repository.read.return_value = Note(
        path="VAULT.md",
        title="Vault",
        modified_at=datetime(2026, 12, 2, tzinfo=UTC),
        content=f"## Deadlines sources\n- `{path}` — задачи",
    )

    with pytest.raises(ValueError, match="inside the notes root"):
        get_notify_paths(repository)


def test_empty_category_is_distinct_from_missing_configuration() -> None:
    repository = Mock(spec=NoteRepository)
    vault = Note(
        path="VAULT.md",
        title="Vault",
        modified_at=datetime(2026, 12, 2, tzinfo=UTC),
        content="## Material sources\n\n## Table sources\n- `reviews.md`",
    )
    repository.read.return_value = vault

    assert get_material(repository) == []
    with pytest.raises(ValueError, match="Deadlines sources"):
        get_notify_paths(repository)


def test_agent_uses_root_map_with_arbitrary_collection_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setattr(markdown_notes, "DATA_ROOT", tmp_path)
    folder = tmp_path / "My collection"
    folder.mkdir()
    (folder / "reading.md").write_text("# My reading list", encoding="utf-8")
    (folder / "reviews.md").write_text("# My reviews", encoding="utf-8")
    (folder / "assignments.md").write_text("- [ ] Lab - 03.12.26", encoding="utf-8")
    (tmp_path / "VAULT.md").write_text(
        "## Material sources\n- `My collection/reading.md`\n"
        "## Table sources\n- `My collection/reviews.md`\n"
        "## Deadlines sources\n- `My collection/assignments.md`\n",
        encoding="utf-8",
    )

    agent = create_agent("unused", "http://localhost:11434", tmp_path, 120)

    assert [note.path for note in agent.functions["get_material"]()] == [
        "My collection/reading.md"
    ]
    assert [note.path for note in agent.functions["get_table"]()] == [
        "My collection/reviews.md"
    ]
    assert agent.functions["get_notify_paths"]() == ["My collection/assignments.md"]
    assert "My collection/reading.md" in agent.context


@pytest.mark.parametrize(
    "tool, section", [(get_material, "Material sources"), (get_table, "Table sources")]
)
def test_source_tool_reads_only_configured_file(tool: Callable, section: str) -> None:
    repository = Mock(spec=NoteRepository)
    vault = Note(
        path="VAULT.md",
        title="Vault",
        content=f"### {section}\n- `one.md`\n- `two.md`",
        modified_at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    note = vault.model_copy(
        update={"path": "two.md", "content": "| Name | Score |\n| Book | 8/10 |"}
    )
    repository.read.side_effect = lambda path: vault if path == "VAULT.md" else note

    assert tool(repository, path="two.md") == [note]
    assert [call.args[0] for call in repository.read.call_args_list] == [
        "VAULT.md",
        "two.md",
    ]
    with pytest.raises(ValueError, match="not configured"):
        tool(repository, path="private.md")
    repository.read.side_effect = NoteReadError("Missing source")
    with pytest.raises(NoteReadError, match="Missing source"):
        tool(repository)
