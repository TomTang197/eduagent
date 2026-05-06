import unittest

from app.agents.qa_agent import QAAgent
from app.services.conversation_memory import ConversationMemory
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService


class RagContractTest(unittest.TestCase):
    def test_low_confidence_answer_creates_reviewable_gap_and_memory_summary(self) -> None:
        knowledge = KnowledgeService()
        gap_service = KnowledgeGapService()
        memory = ConversationMemory(window_size=2)
        agent = QAAgent(
            knowledge_service=knowledge,
            gap_service=gap_service,
            memory=memory,
        )

        result = agent.answer(
            question="Explain an unknown deployment strategy",
            course_id="python-backend",
            conversation_id="conversation-1",
        )

        self.assertTrue(result.low_confidence)
        self.assertEqual(len(gap_service.list_open_gaps()), 1)
        self.assertIn("conversation-1", memory.summarize("conversation-1"))

    def test_stream_answer_emits_sse_compatible_events(self) -> None:
        knowledge = KnowledgeService()
        knowledge.ingest_document(
            course_id="python-backend",
            title="FastAPI Basics",
            body="FastAPI dependency injection shares request-scoped services.",
        )
        agent = QAAgent(knowledge_service=knowledge)

        events = list(
            agent.stream_answer(
                question="How does FastAPI dependency injection work?",
                course_id="python-backend",
                conversation_id="conversation-2",
            )
        )

        self.assertEqual(events[0]["event"], "answer.started")
        self.assertEqual(events[-1]["event"], "answer.completed")
        self.assertTrue(any(event["event"] == "answer.citation" for event in events))


if __name__ == "__main__":
    unittest.main()
