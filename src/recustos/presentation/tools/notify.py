from datetime import datetime

from recustos.domain.notify import Notify


def render_answer(answer: str | list[Notify]) -> str:
    if isinstance(answer, str):
        return answer
    if not answer:
        return "Подходящих задач нет."
    today = datetime.now().astimezone().date()
    lines = [f"Задачи Notify на {today:%d.%m.%Y}"]
    for number, item in enumerate(answer, start=1):
        when = f"{item.deadline:%d.%m.%Y}" if item.deadline else "Без точной даты"
        if item.deadline is not None and item.deadline < today:
            when += f" — просрочено на {(today - item.deadline).days} дн."
        elif item.deadline == today:
            when += " — сегодня"
        lines.append(f"\n{number}. {item.title}\nСрок: {when}\nИсточник: {item.source}")
    return "\n".join(lines)
