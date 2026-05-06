"""Contract tests for rerankers and RRF hybrid retrieval.

Tests verify:
1. CohereReranker with fake transport
2. CrossEncoderReranker deterministic scoring
3. FakeApiReranker for testing
4. RRF scoring produces correct rank fusion
5. HybridRetriever with RRF + reranker integration
"""

import unittest

from app.rag.reranker import CohereReranker, CrossEncoderReranker, FakeApiReranker
from app.rag.retrieval import (
    BM25KeywordRetriever,
    DeterministicReranker,
    HybridRetriever,
    InMemoryVectorStore,
    RetrievedChunk,
    StaticEmbeddingProvider,
)

SAMPLE_CANDIDATES = [
    RetrievedChunk(chunk_id="c1", document_id="d1", course_id="py", title="DI", text="FastAPI dependency injection shares services.", score=0.8),
    RetrievedChunk(chunk_id="c2", document_id="d1", course_id="py", title="DI", text="Dependencies can be nested and overridden.", score=0.6),
    RetrievedChunk(chunk_id="c3", document_id="d2", course_id="py", title="DB", text="PostgreSQL provides ACID transactions.", score=0.4),
]

SAMPLE_CHUNKS = [
    {"chunk_id": "c1", "document_id": "d1", "course_id": "py", "title": "DI", "text": "FastAPI dependency injection shares services."},
    {"chunk_id": "c2", "document_id": "d1", "course_id": "py", "title": "DI", "text": "Dependencies can be nested and overridden."},
    {"chunk_id": "c3", "document_id": "d2", "course_id": "py", "title": "DB", "text": "PostgreSQL provides ACID transactions."},
]


class FakeCohereTransport:
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        docs = payload.get("documents", [])
        top_n = int(payload.get("top_n", len(docs)))  # type: ignore[arg-type]
        results = [{"index": i, "relevance_score": 1.0 - i * 0.2} for i in range(min(top_n, len(docs)))]  # type: ignore[arg-type]
        return {"results": results}


class CohereRerankerContractTest(unittest.TestCase):
    def test_rerank_with_fake_transport(self) -> None:
        reranker = CohereReranker(api_key="test-key", transport=FakeCohereTransport())
        results = reranker.rerank("dependency injection", SAMPLE_CANDIDATES, limit=2)
        self.assertEqual(len(results), 2)
        self.assertGreaterEqual(results[0].score, results[1].score)

    def test_empty_candidates(self) -> None:
        reranker = CohereReranker(api_key="test-key", transport=FakeCohereTransport())
        results = reranker.rerank("anything", [], limit=5)
        self.assertEqual(results, [])


class CrossEncoderRerankerContractTest(unittest.TestCase):
    def test_rerank_by_term_overlap(self) -> None:
        reranker = CrossEncoderReranker()
        results = reranker.rerank("FastAPI dependency", SAMPLE_CANDIDATES, limit=2)
        self.assertEqual(len(results), 2)
        self.assertIn("FastAPI", results[0].text)

    def test_limit_respected(self) -> None:
        reranker = CrossEncoderReranker()
        results = reranker.rerank("query", SAMPLE_CANDIDATES, limit=1)
        self.assertEqual(len(results), 1)


class FakeApiRerankerContractTest(unittest.TestCase):
    def test_rerank_combines_original_score_and_overlap(self) -> None:
        reranker = FakeApiReranker()
        results = reranker.rerank("dependency injection", SAMPLE_CANDIDATES, limit=3)
        self.assertEqual(len(results), 3)
        self.assertGreaterEqual(results[0].score, results[1].score)


class RRFHybridRetrieverContractTest(unittest.TestCase):
    def test_rrf_fusion_produces_results(self) -> None:
        embeddings = StaticEmbeddingProvider()
        vector_store = InMemoryVectorStore(embedding_provider=embeddings)
        vector_store.index(SAMPLE_CHUNKS)

        retriever = HybridRetriever(
            vector_store=vector_store,
            keyword_retriever=BM25KeywordRetriever(SAMPLE_CHUNKS),
            reranker=DeterministicReranker(),
        )
        results = retriever.retrieve(course_id="py", query="FastAPI dependency", limit=2)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(r.course_id == "py" for r in results))

    def test_rrf_scores_are_normalized(self) -> None:
        embeddings = StaticEmbeddingProvider()
        vector_store = InMemoryVectorStore(embedding_provider=embeddings)
        vector_store.index(SAMPLE_CHUNKS)

        retriever = HybridRetriever(
            vector_store=vector_store,
            keyword_retriever=BM25KeywordRetriever(SAMPLE_CHUNKS),
            reranker=DeterministicReranker(),
        )
        results = retriever.retrieve(course_id="py", query="dependency injection", limit=3)
        for r in results:
            self.assertGreater(r.score, 0)
            self.assertLess(r.score, 1.0)


if __name__ == "__main__":
    unittest.main()
