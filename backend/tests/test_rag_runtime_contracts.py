import unittest

from app.agents.qa_agent import QAAgent
from app.rag.deepseek import DeepSeekChatProvider
from app.rag.pipeline import RagPipeline
from app.rag.retrieval import (
    BM25KeywordRetriever,
    DeterministicReranker,
    HybridRetriever,
    InMemoryVectorStore,
    StaticEmbeddingProvider,
)
from app.services.knowledge_service import KnowledgeService


class FakeTransport:
    def __init__(self) -> None:
        self.requests: list[dict[str, object]] = []

    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, object]) -> dict[str, object]:
        self.requests.append({"url": url, "headers": headers, "payload": payload})
        return {
            "choices": [
                {
                    "message": {
                        "content": "FastAPI dependencies share request scoped services."
                    }
                }
            ]
        }


class RagRuntimeContractTest(unittest.TestCase):
    def test_hybrid_retriever_combines_keyword_vector_and_rerank_scores(self) -> None:
        chunks = [
            {
                "chunk_id": "chunk-1",
                "document_id": "doc-1",
                "course_id": "python-backend",
                "title": "FastAPI Dependencies",
                "text": "FastAPI dependency injection shares request scoped services.",
            },
            {
                "chunk_id": "chunk-2",
                "document_id": "doc-2",
                "course_id": "python-backend",
                "title": "Unrelated",
                "text": "Frontend styling uses component libraries.",
            },
        ]
        embeddings = StaticEmbeddingProvider()
        vector_store = InMemoryVectorStore(embedding_provider=embeddings)
        vector_store.index(chunks)
        retriever = HybridRetriever(
            vector_store=vector_store,
            keyword_retriever=BM25KeywordRetriever(chunks),
            reranker=DeterministicReranker(),
        )

        results = retriever.retrieve(
            course_id="python-backend",
            query="How does FastAPI dependency injection share services?",
            limit=2,
        )

        self.assertEqual(results[0].chunk_id, "chunk-1")
        self.assertGreater(results[0].score, results[-1].score)
        self.assertEqual(results[0].title, "FastAPI Dependencies")

    def test_deepseek_provider_uses_injected_transport_without_exposing_secret(self) -> None:
        transport = FakeTransport()
        provider = DeepSeekChatProvider(
            api_key="secret-token",
            model="deepseek-chat",
            transport=transport,
        )

        answer = provider.generate(
            question="What is dependency injection?",
            contexts=["Dependency injection shares services."],
        )

        self.assertEqual(answer, "FastAPI dependencies share request scoped services.")
        request = transport.requests[0]
        self.assertEqual(request["headers"]["Authorization"], "Bearer secret-token")
        self.assertNotIn("secret-token", str(request["payload"]))

    def test_qa_agent_can_use_rag_pipeline_for_citation_backed_answer(self) -> None:
        knowledge = KnowledgeService()
        knowledge.ingest_document(
            course_id="python-backend",
            title="FastAPI Dependencies",
            body="FastAPI dependency injection shares request scoped services.",
        )
        pipeline = RagPipeline.from_knowledge_service(
            knowledge_service=knowledge,
            llm_provider=DeepSeekChatProvider(
                api_key="secret-token",
                model="deepseek-chat",
                transport=FakeTransport(),
            ),
        )
        agent = QAAgent(knowledge_service=knowledge, rag_pipeline=pipeline)

        result = agent.answer(
            question="How does FastAPI dependency injection work?",
            course_id="python-backend",
            conversation_id="rag-runtime-1",
        )

        self.assertFalse(result.low_confidence)
        self.assertGreaterEqual(result.confidence, 0.8)
        self.assertEqual(result.citations[0].title, "FastAPI Dependencies")
        self.assertEqual(result.trace["retrieval_strategy"], "hybrid_rag_pipeline")


if __name__ == "__main__":
    unittest.main()
