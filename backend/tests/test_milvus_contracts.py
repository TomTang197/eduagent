"""Contract tests for Milvus vector store and embedding providers.

Tests verify:
1. MilvusVectorStore index/search with FakeMilvusClient
2. MilvusIndexManager lifecycle (create, drop, rebuild)
3. FakeEmbeddingProvider determinism
4. HybridRetriever works with MilvusVectorStore as drop-in
"""

import unittest

from app.rag.embedding import FakeEmbeddingProvider
from app.rag.milvus_store import (
    FakeMilvusClient,
    MilvusConfig,
    MilvusIndexManager,
    MilvusVectorStore,
)
from app.rag.retrieval import (
    BM25KeywordRetriever,
    DeterministicReranker,
    HybridRetriever,
)


SAMPLE_CHUNKS = [
    {
        "chunk_id": "c1",
        "document_id": "d1",
        "course_id": "python-backend",
        "title": "FastAPI DI",
        "text": "FastAPI dependency injection shares request-scoped services.",
    },
    {
        "chunk_id": "c2",
        "document_id": "d1",
        "course_id": "python-backend",
        "title": "FastAPI DI",
        "text": "Dependencies can be nested and override for testing.",
    },
    {
        "chunk_id": "c3",
        "document_id": "d2",
        "course_id": "data-science",
        "title": "Pandas Basics",
        "text": "Pandas DataFrames store tabular data with labeled columns.",
    },
]


class MilvusVectorStoreContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = FakeMilvusClient()
        self.embeddings = FakeEmbeddingProvider(dimensions=8)
        self.store = MilvusVectorStore(
            client=self.client,
            embedding_provider=self.embeddings,
            config=MilvusConfig(collection_name="test_chunks"),
        )

    def test_index_and_search(self) -> None:
        self.store.index(SAMPLE_CHUNKS)
        results = self.store.search(course_id="python-backend", query="dependency injection", limit=2)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(r.course_id == "python-backend" for r in results))

    def test_search_filters_by_course_id(self) -> None:
        self.store.index(SAMPLE_CHUNKS)
        results = self.store.search(course_id="data-science", query="tabular data", limit=5)
        self.assertTrue(all(r.course_id == "data-science" for r in results))

    def test_search_empty_collection(self) -> None:
        results = self.store.search(course_id="python-backend", query="anything", limit=3)
        self.assertEqual(results, [])

    def test_upsert_replaces_existing_chunks(self) -> None:
        self.store.index(SAMPLE_CHUNKS[:1])
        updated = [{**SAMPLE_CHUNKS[0], "text": "Updated content about FastAPI DI."}]
        self.store.index(updated)
        results = self.store.search(course_id="python-backend", query="updated content", limit=1)
        self.assertEqual(len(results), 1)


class MilvusIndexManagerContractTest(unittest.TestCase):
    def test_lifecycle_create_drop_rebuild(self) -> None:
        client = FakeMilvusClient()
        embeddings = FakeEmbeddingProvider(dimensions=8)
        manager = MilvusIndexManager(client=client, embedding_provider=embeddings)

        self.assertFalse(manager.collection_exists("test_lifecycle"))
        manager.create_collection("test_lifecycle")
        self.assertTrue(manager.collection_exists("test_lifecycle"))
        manager.drop_collection("test_lifecycle")
        self.assertFalse(manager.collection_exists("test_lifecycle"))

    def test_rebuild_reindexes_chunks(self) -> None:
        client = FakeMilvusClient()
        embeddings = FakeEmbeddingProvider(dimensions=8)
        manager = MilvusIndexManager(client=client, embedding_provider=embeddings)

        manager.rebuild(SAMPLE_CHUNKS, collection_name="rebuild_test")
        self.assertTrue(manager.collection_exists("rebuild_test"))

        store = MilvusVectorStore(
            client=client,
            embedding_provider=embeddings,
            config=MilvusConfig(collection_name="rebuild_test"),
        )
        results = store.search(course_id="python-backend", query="FastAPI", limit=3)
        self.assertGreater(len(results), 0)


class FakeEmbeddingProviderContractTest(unittest.TestCase):
    def test_deterministic_embedding(self) -> None:
        provider = FakeEmbeddingProvider(dimensions=8)
        vec1 = provider.embed("hello world")
        vec2 = provider.embed("hello world")
        self.assertEqual(vec1, vec2)
        self.assertEqual(len(vec1), 8)

    def test_different_texts_produce_different_vectors(self) -> None:
        provider = FakeEmbeddingProvider(dimensions=8)
        vec1 = provider.embed("FastAPI dependency injection")
        vec2 = provider.embed("Pandas DataFrames")
        self.assertNotEqual(vec1, vec2)


class HybridRetrieverWithMilvusContractTest(unittest.TestCase):
    def test_hybrid_retriever_with_milvus_store(self) -> None:
        client = FakeMilvusClient()
        embeddings = FakeEmbeddingProvider(dimensions=8)
        store = MilvusVectorStore(
            client=client,
            embedding_provider=embeddings,
            config=MilvusConfig(collection_name="hybrid_test"),
        )
        store.index(SAMPLE_CHUNKS)

        retriever = HybridRetriever(
            vector_store=store,
            keyword_retriever=BM25KeywordRetriever(SAMPLE_CHUNKS),
            reranker=DeterministicReranker(),
        )
        results = retriever.retrieve(course_id="python-backend", query="dependency injection", limit=2)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(r.course_id == "python-backend" for r in results))


if __name__ == "__main__":
    unittest.main()
