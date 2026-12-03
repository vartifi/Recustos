from recustos.domain.notes import Note


def render_notes(notes: list[Note]) -> str:
    return "\n\n".join(
        f"{note.title}\nИсточник: {note.path}\n\n{note.content}" for note in notes
    )
