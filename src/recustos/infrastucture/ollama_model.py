from typing import Any

from ollama import Client


class OllamaModel:
    def __init__(
        self,
        model: str,
        host: str = "http://localhost:11434",
        timeout: float = 120.0,
    ) -> None:
        self.model = model
        self.client = Client(host=host, timeout=timeout)

    def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> dict[str, Any]:
        definitions = [
            {
                "type": "function",
                "function": {
                    key: value for key, value in tool.items() if key != "type"
                },
            }
            for tool in tools
        ]
        response = self.client.chat(
            model=self.model,
            messages=messages,
            tools=definitions,
            think=False,
            stream=False,
        )
        return response.message.model_dump(exclude_none=True)
