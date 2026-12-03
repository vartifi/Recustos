from httpx import ConnectError, HTTPStatusError, TimeoutException


def render_error(error: Exception) -> str:
    if isinstance(error, TimeoutException):
        return "Ошибка: DeepSeek не ответила за отведённое время."
    if isinstance(error, (ConnectionError, ConnectError)):
        return "Ошибка: не удалось подключиться к DeepSeek. Проверь сеть и адрес API."
    if isinstance(error, HTTPStatusError):
        status = error.response.status_code
        if status == 401:
            return "Ошибка: неверный API-ключ DeepSeek."
        if status == 402:
            return "Ошибка: недостаточно средств на балансе DeepSeek."
        if status == 429:
            return "Ошибка: превышен лимит запросов DeepSeek. Попробуй позже."
        return f"Ошибка DeepSeek API: HTTP {status}."
    return f"Ошибка: {error}"
