"""Milvus-backed vector store for production RAG retrieval.

MilvusVectorStore implements the same ``index`` / ``search`` interface as
InMemoryVectorStore so it can be injected into HybridRetriever with zero
changes to the retrieval pipeline.

MilvusIndexManager handles collection lifecycle: create, drop, rebuild.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.rag.retrieval import RetrievedChunk, _to_retrieved_chunk


# ── Protocols ───────────────────────────────────────────────────────────


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]: ...

    @property
    def dimensions(self) -> int: ...


class MilvusClient(Protocol):
    """Thin protocol over pymilvus to keep tests SDK-free."""

    def has_collection(self, collection_name: str) -> bool: ...
    def create_collection(self, collection_name: str, schema: Any) -> None: ...
    def create_index(self, collection_name: str, field_name: str, index_params: Any) -> None: ...
    def insert(self, collection_name: str, data: list[dict[str, Any]]) -> Any: ...
    def upsert(self, collection_name: str, data: list[dict[str, Any]]) -> Any: ...
    def search(
        self,
        collection_name: str,
        data: list[list[float]],
        anns_field: str,
        param: dict[str, Any],
        limit: int,
        expr: str | None,
        output_fields: list[str],
    ) -> Any: ...
    def drop_collection(self, collection_name: str) -> None: ...
    def load_collection(self, collection_name: str) -> None: ...


# ── Data ────────────────────────────────────────────────────────────────


COLLECTION_NAME = "knowledge_chunks"
EMBEDDING_FIELD = "embedding"


@dataclass(frozen=True)
class MilvusConfig:
    uri: str = "http://localhost:19530"
    collection_name: str = COLLECTION_NAME
    metric_type: str = "COSINE"
    index_type: str = "IVF_FLAT"
    nlist: int = 128
    nprobe: int = 16


# ── Vector Store ────────────────────────────────────────────────────────


class MilvusVectorStore:
    """Production vector store backed by Milvus.

    Drop-in replacement for InMemoryVectorStore — same ``index()`` and
    ``search()`` method signatures.
    """

    def __init__(
        self,
        client: MilvusClient,
        embedding_provider: EmbeddingProvider,
        config: MilvusConfig | None = None,
    ) -> None:
        self._client = client
        self._embedding_provider = embedding_provider
        self._config = config or MilvusConfig()

    def ensure_collection(self) -> None:
        """Create the collection and index if they do not exist."""
        if self._client.has_collection(self._config.collection_name):
            return
        schema = _build_schema(self._embedding_provider.dimensions)
        self._client.create_collection(self._config.collection_name, schema)
        self._client.create_index(
            self._config.collection_name,
            EMBEDDING_FIELD,
            {
                "metric_type": self._config.metric_type,
                "index_type": self._config.index_type,
                "params": {"nlist": self._config.nlist},
            },
        )
        self._client.load_collection(self._config.collection_name)

    def index(self, chunks: list[dict[str, str]]) -> None:
        """Embed and upsert all chunks into Milvus."""
        if not chunks:
            return
        self.ensure_collection()
        batch: list[dict[str, Any]] = []
        for chunk in chunks:
            vector = self._embedding_provider.embed(chunk["text"])
            batch.append({
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "course_id": chunk["course_id"],
                "title": chunk["title"],
                "text": chunk["text"],
                EMBEDDING_FIELD: vector,
            })
        # Upsert in batches of 1000 to stay within Milvus limits
        for i in range(0, len(batch), 1000):
            self._client.upsert(self._config.collection_name, batch[i : i + 1000])

    def search(self, course_id: str, query: str, limit: int) -> list[RetrievedChunk]:
        """Run ANN search filtered by course_id."""
        self.ensure_collection()
        query_vector = self._embedding_provider.embed(query)
        results = self._client.search(
            collection_name=self._config.collection_name,
            data=[query_vector],
            anns_field=EMBEDDING_FIELD,
            param={
                "metric_type": self._config.metric_type,
                "params": {"nprobe": self._config.nprobe},
            },
            limit=limit,
            expr=f'course_id == "{course_id}"',
            output_fields=["chunk_id", "document_id", "course_id", "title", "text"],
        )
        chunks: list[RetrievedChunk] = []
        for hits in results:
            for hit in hits:
                entity = hit.entity if hasattr(hit, "entity") else hit
                chunk = {
                    "chunk_id": _field(entity, "chunk_id"),
                    "document_id": _field(entity, "document_id"),
                    "course_id": _field(entity, "course_id"),
                    "title": _field(entity, "title"),
                    "text": _field(entity, "text"),
                }
                score = hit.distance if hasattr(hit, "distance") else hit.get("distance", 0.0)
                chunks.append(_to_retrieved_chunk(chunk, float(score)))
        return chunks


# ── Index Lifecycle Manager ─────────────────────────────────────────────


class MilvusIndexManager:
    """Handles collection lifecycle: create, drop, rebuild."""

    def __init__(self, client: MilvusClient, embedding_provider: EmbeddingProvider) -> None:
        self._client = client
        self._embedding_provider = embedding_provider

    def create_collection(self, collection_name: str = COLLECTION_NAME) -> None:
        if self._client.has_collection(collection_name):
            return
        schema = _build_schema(self._embedding_provider.dimensions)
        self._client.create_collection(collection_name, schema)

    def drop_collection(self, collection_name: str = COLLECTION_NAME) -> None:
        if self._client.has_collection(collection_name):
            self._client.drop_collection(collection_name)

    def rebuild(
        self,
        chunks: list[dict[str, str]],
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        """Drop and recreate the collection, then re-index all chunks."""
        self.drop_collection(collection_name)
        store = MilvusVectorStore(
            client=self._client,
            embedding_provider=self._embedding_provider,
            config=MilvusConfig(collection_name=collection_name),
        )
        store.index(chunks)

    def collection_exists(self, collection_name: str = COLLECTION_NAME) -> bool:
        return self._client.has_collection(collection_name)


# ── In-Memory Fake (for tests) ──────────────────────────────────────────


class FakeMilvusClient:
    """In-memory Milvus client for contract tests — no pymilvus required."""

    def __init__(self) -> None:
        self._collections: dict[str, list[dict[str, Any]]] = {}

    def has_collection(self, collection_name: str) -> bool:
        return collection_name in self._collections

    def create_collection(self, collection_name: str, schema: Any) -> None:
        self._collections[collection_name] = []

    def create_index(self, collection_name: str, field_name: str, index_params: Any) -> None:
        pass  # No-op for in-memory

    def load_collection(self, collection_name: str) -> None:
        pass  # No-op for in-memory

    def insert(self, collection_name: str, data: list[dict[str, Any]]) -> Any:
        self._collections[collection_name].extend(data)

    def upsert(self, collection_name: str, data: list[dict[str, Any]]) -> Any:
        records = self._collections.setdefault(collection_name, [])
        existing_ids = {r["chunk_id"] for r in records}
        for item in data:
            if item["chunk_id"] in existing_ids:
                records[:] = [r for r in records if r["chunk_id"] != item["chunk_id"]]
            records.append(item)

    def search(
        self,
        collection_name: str,
        data: list[list[float]],
        anns_field: str,
        param: dict[str, Any],
        limit: int,
        expr: str | None,
        output_fields: list[str],
    ) -> list[list[dict[str, Any]]]:
        """Brute-force cosine similarity search for testing."""
        import math

        query_vector = data[0]
        records = self._collections.get(collection_name, [])

        # Parse simple expr like 'course_id == "python-backend"'
        filter_field, filter_value = None, None
        if expr:
            parts = expr.replace('"', "").replace("'", "").split("==")
            if len(parts) == 2:
                filter_field = parts[0].strip()
                filter_value = parts[1].strip()

        scored: list[tuple[float, dict[str, Any]]] = []
        for record in records:
            if filter_field and record.get(filter_field) != filter_value:
                continue
            vec = record.get(anns_field, [])
            score = _cosine(query_vector, vec)
            hit = {field: record.get(field, "") for field in output_fields}
            hit["distance"] = score
            scored.append((score, hit))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [[item for _, item in scored[:limit]]]

    def drop_collection(self, collection_name: str) -> None:
        self._collections.pop(collection_name, None)


# ── Helpers ─────────────────────────────────────────────────────────────


def _build_schema(dimensions: int) -> dict[str, Any]:
    """Return a Milvus-compatible schema definition."""
    return {
        "fields": [
            {"name": "chunk_id", "dtype": "VARCHAR", "max_length": 64, "is_primary": True},
            {"name": "document_id", "dtype": "VARCHAR", "max_length": 64},
            {"name": "course_id", "dtype": "VARCHAR", "max_length": 64},
            {"name": "title", "dtype": "VARCHAR", "max_length": 512},
            {"name": "text", "dtype": "VARCHAR", "max_length": 8192},
            {"name": EMBEDDING_FIELD, "dtype": "FLOAT_VECTOR", "dim": dimensions},
        ],
    }


def _field(entity: Any, name: str) -> str:
    if hasattr(entity, "get"):
        return str(entity.get(name, ""))
    return str(getattr(entity, name, ""))


def _cosine(a: list[float], b: list[float]) -> float:
    import math

    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
