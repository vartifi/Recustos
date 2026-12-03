from pathlib import Path

from recustos.application.agent import NoteAgent
from recustos.application.tools.notes import NoteTools
from recustos.infrastucture.deepseek_model import DeepSeekModel
from recustos.infrastucture.markdown_notes import DATA_ROOT, MarkdownNoteRepository


def create_agent(
    model: str, host: str, notes: Path | None, timeout: float
) -> NoteAgent:
    repository = MarkdownNoteRepository(notes or DATA_ROOT)
    folder = repository.get_folder()
    context = f"Содержимое корня хранилища: {folder.model_dump_json()}"
    if "VAULT.md" in folder.notes:
        note = repository.read("VAULT.md")
        context += (
            "\nКарта VAULT.md; все пути в ней относительны корню инструментов:\n"
            f"{note.content}"
        )
    return NoteAgent(
        model=DeepSeekModel(model=model, host=host, timeout=timeout),
        tools=NoteTools(repository),
        context=context,
    )
