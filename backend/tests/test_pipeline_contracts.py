import unittest

from app.services.pipeline_run_service import PipelineRunService


class PipelineContractTest(unittest.TestCase):
    def test_complex_intent_persists_progress_and_completes_steps(self) -> None:
        service = PipelineRunService()
        run = service.start(
            intent="Help me prepare for a backend interview from my resume",
            payload={
                "resume_id": "resume-1",
                "resume_text": "Built FastAPI services with PostgreSQL.",
                "target_role": "Backend Developer",
            },
        )

        self.assertGreaterEqual(run.complexity_score, 3)
        self.assertEqual(service.progress(run.run_id)[0]["status"], "pending")

        completed = service.execute(run.run_id)

        self.assertEqual(completed.status, "completed")
        self.assertTrue(all(step["status"] == "completed" for step in service.progress(run.run_id)))


if __name__ == "__main__":
    unittest.main()
