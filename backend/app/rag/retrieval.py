from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import re
from typing import Protocol


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    course_id: str
    title: str
    text: str
    score: float


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]:
        pass


class StaticEmbeddingProvider:
    def embed(self, text: str) -> list[float]:
        tokens = _tokens(text)
        return [
            float(tokens.count("fastapi")),
            float(tokens.count("dependency") + tokens.count("dependencies")),
            float(tokens.count("service") + tokens.count("services")),
            float(len(set(tokens))),
        ]


class InMemoryVectorStore:
    def __init__(self, embedding_provider: EmbeddingProvider) -> None:
        self._embedding_provider = embedding_provider
        self._items: list[tuple[dict[str, str], list[float]]] = []

    def index(self, chunks: list[dict[str, str]]) -> None:
        self._items = [
            (chunk, self._embedding_provider.embed(chunk["text"]))
            for chunk in chunks
        ]

    def search(self, course_id: str, query: str, limit: int) -> list[RetrievedChunk]:
        query_vector = self._embedding_provider.embed(query)
        scored: list[RetrievedChunk] = []
        for chunk, vector in self._items:
            if chunk["course_id"] != course_id:
                continue
            score = _cosine_similarity(query_vector, vector)
            scored.append(_to_retrieved_chunk(chunk, score))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]


class BM25KeywordRetriever:
    def __init__(self, chunks: list[dict[str, str]]) -> None:
        self._chunks = chunks
        self._documents = [_tokens(chunk["text"]) for chunk in chunks]
        self._average_length = (
            sum(len(document) for document in self._documents) / max(len(self._documents), 1)
        )

    def search(self, course_id: str, query: str, limit: int) -> list[RetrievedChunk]:
        query_terms = _tokens(query)
        scored: list[RetrievedChunk] = []
        for chunk, document_terms in zip(self._chunks, self._documents, strict=True):
            if chunk["course_id"] != course_id:
                continue
            score = self._score(query_terms, document_terms)
            scored.append(_to_retrieved_chunk(chunk, score))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]

    def _score(self, query_terms: list[str], document_terms: list[str]) -> float:
        frequencies = Counter(document_terms)
        score = 0.0
        for term in query_terms:
            if frequencies[term] == 0:
                continue
            score += frequencies[term] / (frequencies[term] + 0.5 + 1.5 * len(document_terms) / max(self._average_length, 1.0))
        return score


class DeterministicReranker:
    def rerank(self, query: str, candidates: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        query_terms = set(_tokens(query))
        reranked = [
            RetrievedChunk(
                chunk_id=candidate.chunk_id,
                document_id=candidate.document_id,
                course_id=candidate.course_id,
                title=candidate.title,
                text=candidate.text,
                score=round(candidate.score + len(query_terms & set(_tokens(candidate.text))) * 0.25, 4),
            )
            for candidate in candidates
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:limit]


class HybridRetriever:
    def __init__(
        self,
        vector_store: InMemoryVectorStore,
        keyword_retriever: BM25KeywordRetriever,
        reranker: DeterministicReranker,
    ) -> None:
        self._vector_store = vector_store
        self._keyword_retriever = keyword_retriever
        self._reranker = reranker

    def retrieve(self, course_id: str, query: str, limit: int) -> list[RetrievedChunk]:
        candidates_by_chunk_id: dict[str, RetrievedChunk] = {}
        for candidate in self._vector_store.search(course_id=course_id, query=query, limit=limit * 2):
            candidates_by_chunk_id[candidate.chunk_id] = candidate
        for candidate in self._keyword_retriever.search(course_id=course_id, query=query, limit=limit * 2):
            existing = candidates_by_chunk_id.get(candidate.chunk_id)
            if existing is None:
                candidates_by_chunk_id[candidate.chunk_id] = candidate
            else:
                candidates_by_chunk_id[candidate.chunk_id] = RetrievedChunk(
                    chunk_id=existing.chunk_id,
                    document_id=existing.document_id,
                    course_id=existing.course_id,
                    title=existing.title,
                    text=existing.text,
                    score=existing.score + candidate.score,
                )
        return self._reranker.rerank(query=query, candidates=list(candidates_by_chunk_id.values()), limit=limit)


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(left_value * right_value for left_value, right_value in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _to_retrieved_chunk(chunk: dict[str, str], score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk["chunk_id"],
        document_id=chunk["document_id"],
        course_id=chunk["course_id"],
        title=chunk["title"],
        text=chunk["text"],
        score=round(score, 4),
    )
