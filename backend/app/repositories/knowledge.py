from __future__ import annotations

from app.domain.models import KnowledgeDocument
from app.persistence.sql import SqlCommand, SqlExecutor


class PostgresKnowledgeDocumentRepository:
    def __init__(self, executor: SqlExecutor) -> None:
        self._executor = executor

    def save(self, document: KnowledgeDocument) -> None:
        self._executor.execute(
            SqlCommand(
                statement="""
INSERT INTO knowledge_documents (document_id, course_id, title, body, metadata)
VALUES ($1, $2, $3, $4, $5)
""".strip(),
                parameters=(
                    document.document_id,
                    document.course_id,
                    document.title,
                    document.body,
                    {},
                ),
            )
        )
        for chunk in document.chunks:
            self._executor.execute(
                SqlCommand(
                    statement="""
INSERT INTO knowledge_chunks (chunk_id, document_id, course_id, text, position, metadata)
VALUES ($1, $2, $3, $4, $5, $6)
""".strip(),
                    parameters=(
                        chunk.chunk_id,
                        chunk.document_id,
                        chunk.course_id,
                        chunk.text,
                        chunk.position,
                        chunk.metadata,
                    ),
                )
            )
