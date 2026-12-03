from typing import cast

from recustos.domain.notes import Note
from recustos.domain.notify import Notify
from recustos.presentation.tools.notes import render_notes
from recustos.presentation.tools.notify import render_answer as render_notify


def render_answer(answer: str | list[Notify] | list[Note]) -> str:
    if isinstance(answer, str):
        return answer
    if answer and isinstance(answer[0], Note):
        return render_notes(cast(list[Note], answer))
    return render_notify(cast(list[Notify], answer))
