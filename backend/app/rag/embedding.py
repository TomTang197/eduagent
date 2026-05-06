"""Real embedding providers for production RAG retrieval.

ApiEmbeddingProvider calls an OpenAI-compatible /embeddings endpoint
to produce dense vectors.  It implements the EmbeddingProvider protocol
defined in retrieval.py so it can be injected into any VectorStore.
"""

from __future__ import annotations

import json
from typing import Protocol
from urllib import request


class JsonTransport(Protocol):
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        pass


class HttpJsonTransport:
    """Minimal HTTP client for JSON POST requests (no external deps)."""

    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self._timeout_seconds = timeout_seconds

    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        body = json.dumps(payload).encode("utf-8")
        http_request = request.Request(url=url, data=body, headers=headers, method="POST")
        with request.urlopen(http_request, timeout=self._timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))


class ApiEmbeddingProvider:
    """Calls an OpenAI-compatible embedding API.

    Works with OpenAI, Azure OpenAI, and any provider that exposes
    the same ``POST /embeddings`` contract.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small",
        endpoint: str = "https://api.openai.com/v1/embeddings",
        dimensions: int = 512,
        transport: JsonTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._endpoint = endpoint
        self._dimensions = dimensions
        self._transport = transport or HttpJsonTransport()

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        payload: dict[str, object] = {
            "model": self._model,
            "input": texts,
            "dimensions": self._dimensions,
        }
        response = self._transport.post_json(
            url=self._endpoint,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            payload=payload,
        )
        data = response.get("data", [])
        embeddings: list[list[float]] = []
        for item in sorted(data, key=lambda x: x.get("index", 0)):  # type: ignore[union-attr]
            embeddings.append(item["embedding"])  # type: ignore[index]
        return embeddings


class FakeEmbeddingProvider:
    """Deterministic embedding provider for contract tests.

    Produces a fixed-dimension vector based on simple text hashing so
    that tests are repeatable without an external API.
    """

    def __init__(self, dimensions: int = 8) -> None:
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed(self, text: str) -> list[float]:
        h = hash(text) & 0xFFFFFFFF
        return [float((h >> (i * 4)) & 0xF) / 15.0 for i in range(self._dimensions)]
