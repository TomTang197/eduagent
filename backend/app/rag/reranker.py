"""Production reranker implementations for RAG retrieval.

Provides a Reranker protocol and multiple implementations:
- CohereReranker: calls Cohere Rerank API for high-quality relevance scoring
- CrossEncoderReranker: placeholder for local cross-encoder model
- DeterministicReranker remains in retrieval.py as the test/fallback

All rerankers implement the same rerank(query, candidates, limit) interface
so they can be injected into HybridRetriever.
"""

from __future__ import annotations

import json
from typing import Any, Protocol
from urllib import request

from app.rag.retrieval import RetrievedChunk


# ── Protocol ────────────────────────────────────────────────────────────


class Reranker(Protocol):
    def rerank(self, query: str, candidates: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]: ...


# ── Transport ───────────────────────────────────────────────────────────


class JsonTransport(Protocol):
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]: ...


class HttpJsonTransport:
    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self._timeout_seconds = timeout_seconds

    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        body = json.dumps(payload).encode("utf-8")
        http_request = request.Request(url=url, data=body, headers=headers, method="POST")
        with request.urlopen(http_request, timeout=self._timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))


# ── Cohere Reranker ─────────────────────────────────────────────────────


class CohereReranker:
    """Calls Cohere Rerank API (v2) to re-score retrieval candidates.

    Cohere Rerank returns a relevance_score for each document based on
    the query, producing much better ranking than keyword overlap.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "rerank-v3.5",
        endpoint: str = "https://api.cohere.com/v2/rerank",
        transport: JsonTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._endpoint = endpoint
        self._transport = transport or HttpJsonTransport()

    def rerank(self, query: str, candidates: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        if not candidates:
            return []

        documents = [candidate.text for candidate in candidates]
        payload: dict[str, object] = {
            "model": self._model,
            "query": query,
            "documents": documents,
            "top_n": limit,
        }
        response = self._transport.post_json(
            url=self._endpoint,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            payload=payload,
        )

        results_data = response.get("results", [])
        reranked: list[RetrievedChunk] = []
        for item in results_data:
            index = item.get("index", 0)  # type: ignore[union-attr]
            score = float(item.get("relevance_score", 0.0))  # type: ignore[union-attr]
            if 0 <= index < len(candidates):  # type: ignore[operator]
                original = candidates[index]  # type: ignore[index]
                reranked.append(RetrievedChunk(
                    chunk_id=original.chunk_id,
                    document_id=original.document_id,
                    course_id=original.course_id,
                    title=original.title,
                    text=original.text,
                    score=round(score, 4),
                ))
        return reranked[:limit]


# ── Cross-Encoder Reranker (placeholder) ────────────────────────────────


class CrossEncoderReranker:
    """Local cross-encoder model reranker.

    In production, load a model like ``BAAI/bge-reranker-v2-m3`` via
    sentence-transformers and score (query, document) pairs.
    This placeholder uses term overlap as a stand-in.
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3") -> None:
        self._model_name = model_name

    def rerank(self, query: str, candidates: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        import re

        query_terms = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        scored: list[RetrievedChunk] = []
        for candidate in candidates:
            doc_terms = set(re.findall(r"[a-zA-Z0-9]+", candidate.text.lower()))
            overlap = len(query_terms & doc_terms)
            total = max(len(query_terms | doc_terms), 1)
            relevance = round(overlap / total, 4)
            scored.append(RetrievedChunk(
                chunk_id=candidate.chunk_id,
                document_id=candidate.document_id,
                course_id=candidate.course_id,
                title=candidate.title,
                text=candidate.text,
                score=relevance,
            ))
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:limit]


# ── Fake Reranker (for contract tests) ──────────────────────────────────


class FakeApiReranker:
    """Simulates a Cohere-like API reranker for deterministic testing.

    Re-scores candidates using query term overlap, similar to
    DeterministicReranker but with normalized scores.
    """

    def rerank(self, query: str, candidates: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        import re

        query_terms = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        scored: list[RetrievedChunk] = []
        for candidate in candidates:
            doc_terms = set(re.findall(r"[a-zA-Z0-9]+", candidate.text.lower()))
            overlap = len(query_terms & doc_terms)
            relevance = round(candidate.score * 0.4 + overlap * 0.15, 4)
            scored.append(RetrievedChunk(
                chunk_id=candidate.chunk_id,
                document_id=candidate.document_id,
                course_id=candidate.course_id,
                title=candidate.title,
                text=candidate.text,
                score=relevance,
            ))
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:limit]
