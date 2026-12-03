import json
import os
from typing import Any

import httpx


class DeepSeekModel:
    def __init__(
        self,
        model: str = "deepseek-flash",
        host: str = "https://api.deepseek.com",
        timeout: float = 120.0,
    ) -> None:
        key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        if not key:
            raise ValueError("Set DEEPSEEK_API_KEY in the environment")
        self.model = model
        self.client = httpx.Client(
            base_url=host.rstrip("/") + "/",
            headers={"Authorization": f"Bearer {key}"},
            timeout=timeout,
        )

    def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> dict[str, Any]:
        history = []
        for message in messages:
            wire = {key: value for key, value in message.items() if key != "tool_name"}
            if message.get("tool_calls"):
                wire["tool_calls"] = [
                    {
                        "id": call["id"],
                        "type": "function",
                        "function": {
                            "name": call["function"]["name"],
                            "arguments": json.dumps(call["function"]["arguments"]),
                        },
                    }
                    for call in message["tool_calls"]
                ]
            history.append(wire)
        definitions = [
            {
                "type": "function",
                "function": {
                    key: value for key, value in tool.items() if key != "type"
                },
            }
            for tool in tools
        ]
        response = self.client.post(
            "chat/completions",
            json={
                "model": self.model,
                "messages": history,
                "tools": definitions,
                "thinking": {"type": "disabled"},
                "stream": False,
            },
        )
        response.raise_for_status()
        message = response.json()["choices"][0]["message"]
        for call in message.get("tool_calls") or []:
            call["function"]["arguments"] = json.loads(call["function"]["arguments"])
        return message
