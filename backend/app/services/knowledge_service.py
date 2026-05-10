from __future__ import annotations

import re
from typing import Any

from app.domain.models import Citation, KnowledgeChunk, KnowledgeDocument, new_id
from app.repositories.protocols import KnowledgeDocumentRepository


class KnowledgeService:
    def __init__(self, document_repository: KnowledgeDocumentRepository | None = None, vector_store: Any | None = None) -> None:
        self._document_repository = document_repository
        self._vector_store = vector_store
        self._documents: dict[str, KnowledgeDocument] = {}
        self._chunks: list[KnowledgeChunk] = []

    def ingest_document(self, course_id: str, title: str, body: str) -> KnowledgeDocument:
        document_id = new_id("doc")
        chunks = [
            KnowledgeChunk(
                chunk_id=new_id("chunk"),
                document_id=document_id,
                course_id=course_id,
                text=text,
                position=index,
                metadata={"title": title},
            )
            for index, text in enumerate(self._split(body))
        ]
        document = KnowledgeDocument(
            document_id=document_id,
            course_id=course_id,
            title=title,
            body=body,
            chunks=chunks,
        )
        self._documents[document_id] = document
        self._chunks.extend(chunks)
        if self._document_repository is not None:
            self._document_repository.save(document)
        return document

    def search(self, course_id: str, query: str, limit: int = 3) -> list[Citation]:
        query_terms = set(self._tokens(query))
        scored: list[tuple[float, KnowledgeChunk]] = []
        for chunk in self._chunks:
            if chunk.course_id != course_id:
                continue
            chunk_terms = set(self._tokens(chunk.text))
            overlap = len(query_terms & chunk_terms)
            score = overlap / max(len(query_terms), 1)
            if score > 0:
                scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        citations: list[Citation] = []
        for score, chunk in scored[:limit]:
            title = chunk.metadata.get("title", "Untitled")
            citations.append(
                Citation(
                    document_id=chunk.document_id,
                    chunk_id=chunk.chunk_id,
                    title=title,
                    score=round(score, 4),
                )
            )
        return citations

    def export_chunks(self) -> list[dict[str, str]]:
        return [
            {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "course_id": chunk.course_id,
                "title": chunk.metadata.get("title", "Untitled"),
                "text": chunk.text,
            }
            for chunk in self._chunks
        ]

    def _split(self, body: str) -> list[str]:
        paragraphs = [
            part.strip()
            for part in re.split(r"\n\s*\n|(?<=[.!?])\s+", body)
            if part.strip()
        ]
        return paragraphs or [body]

    def _tokens(self, value: str) -> list[str]:
        return re.findall(r"[a-zA-Z0-9]+", value.lower())
