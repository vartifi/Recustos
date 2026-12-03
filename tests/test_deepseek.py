import json
from functools import partial
from unittest.mock import Mock

import httpx
import pytest

from recustos.application.agent import NoteAgent
from recustos.application.tools.notes import NoteTools
from recustos.infrastucture.deepseek_model import DeepSeekModel
from recustos.presentation.errors import render_error


def test_deepseek_runs_multiple_tools_and_replays_their_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    requests = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        assert request.url == "https://api.deepseek.com/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert body["thinking"] == {"type": "disabled"}
        assert body["tools"][0]["function"]["name"] == "read_note"
        if len(requests) == 1:
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": f"call_{name}",
                        "type": "function",
                        "function": {"name": name, "arguments": "{}"},
                    }
                    for name in ("get_current_date", "get_current_time")
                ],
            }
        else:
            calls = body["messages"][2]["tool_calls"]
            results = body["messages"][3:]
            assert [item["tool_call_id"] for item in results] == [
                call["id"] for call in calls
            ]
            assert all(call["function"]["arguments"] == "{}" for call in calls)
            assert all("tool_name" not in item for item in results)
            message = {"role": "assistant", "content": "Дата и время получены"}
        return httpx.Response(200, json={"choices": [{"message": message}]})

    client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", partial(client, transport=httpx.MockTransport(respond))
    )
    model = DeepSeekModel()
    agent = NoteAgent(model, NoteTools(Mock()))
    try:
        assert agent.run("Какие дата и время?") == "Дата и время получены"
        assert len(requests) == 2
    finally:
        model.client.close()


def test_deepseek_requires_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        DeepSeekModel()


@pytest.mark.parametrize(
    "status, expected", [(401, "API-ключ"), (402, "средств"), (429, "лимит")]
)
def test_deepseek_api_errors_are_explained(status: int, expected: str) -> None:
    response = httpx.Response(
        status,
        request=httpx.Request("POST", "https://api.deepseek.com/chat/completions"),
    )
    with pytest.raises(httpx.HTTPStatusError) as error:
        response.raise_for_status()
    assert expected in render_error(error.value)
