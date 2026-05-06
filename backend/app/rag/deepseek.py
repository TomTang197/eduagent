from __future__ import annotations

import json
from typing import Protocol
from urllib import request


class JsonTransport(Protocol):
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        pass


class HttpJsonTransport:
    def __init__(
        self,
        opener: object | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self._opener = opener or request.urlopen
        self._timeout_seconds = timeout_seconds

    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        body = json.dumps(payload).encode("utf-8")
        http_request = request.Request(
            url=url,
            data=body,
            headers=headers,
            method="POST",
        )
        with self._opener(http_request, timeout=self._timeout_seconds) as response:  # type: ignore[misc]
            return json.loads(response.read().decode("utf-8"))


class DeepSeekChatProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        transport: JsonTransport,
        endpoint: str = "https://api.deepseek.com/chat/completions",
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._transport = transport
        self._endpoint = endpoint

    def generate(self, question: str, contexts: list[str]) -> str:
        payload: dict[str, object] = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": "Answer only from the supplied context and keep citations traceable.",
                },
                {
                    "role": "user",
                    "content": _build_user_prompt(question=question, contexts=contexts),
                },
            ],
            "temperature": 0.2,
        }
        response = self._transport.post_json(
            url=self._endpoint,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            payload=payload,
        )
        choices = response.get("choices", [])
        if not choices:
            return ""
        message = choices[0].get("message", {})  # type: ignore[index, union-attr]
        return str(message.get("content", ""))  # type: ignore[union-attr]


def _build_user_prompt(question: str, contexts: list[str]) -> str:
    context_block = "\n\n".join(f"Context {index + 1}: {context}" for index, context in enumerate(contexts))
    return f"{context_block}\n\nQuestion: {question}"
