"""Contract tests for the async task queue system.

Tests verify:
1. InMemoryBroker enqueue/dequeue lifecycle
2. Task registration and discovery
3. Worker processing and completion
4. Retry with exponential backoff
5. Dead letter queue for exhausted retries
6. API handler submit_job / job_status integration
"""

import unittest

from app.api.container import build_application_services
from app.api.handlers import EduAgentApi
from app.api.schemas import JobSubmitRequest
from app.queue.broker import (
    InMemoryBroker,
    JobStatus,
    Worker,
    get_task_handler,
    registered_tasks,
)

# Ensure tasks are registered
import app.queue.tasks  # noqa: F401


class InMemoryBrokerContractTest(unittest.TestCase):
    def test_enqueue_and_dequeue(self) -> None:
        broker = InMemoryBroker()
        job = broker.enqueue("index_knowledge", {"course_id": "python-backend"})
        self.assertEqual(job.status, JobStatus.PENDING)

        dequeued = broker.dequeue()
        self.assertIsNotNone(dequeued)
        assert dequeued is not None
        self.assertEqual(dequeued.job_id, job.job_id)
        self.assertEqual(dequeued.status, JobStatus.RUNNING)

    def test_complete_job(self) -> None:
        broker = InMemoryBroker()
        job = broker.enqueue("generate_report", {"report_type": "cohort"})
        broker.dequeue()
        broker.complete(job.job_id, {"status": "done"})

        result = broker.get_job(job.job_id)
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.status, JobStatus.COMPLETED)
        self.assertEqual(result.result, {"status": "done"})

    def test_fail_and_retry(self) -> None:
        broker = InMemoryBroker()
        job = broker.enqueue("batch_grade", {"submission_ids": []}, max_retries=2)

        # First attempt fails
        dequeued = broker.dequeue()
        assert dequeued is not None
        broker.fail(dequeued.job_id, "temporary error")

        # Job should be re-queued
        retried = broker.get_job(job.job_id)
        assert retried is not None
        self.assertEqual(retried.status, JobStatus.PENDING)

    def test_dead_letter_after_max_retries(self) -> None:
        broker = InMemoryBroker()
        job = broker.enqueue("batch_grade", {}, max_retries=1)

        # Exhaust retries
        dequeued = broker.dequeue()
        assert dequeued is not None
        broker.fail(dequeued.job_id, "permanent error")

        dead = broker.get_job(job.job_id)
        assert dead is not None
        self.assertEqual(dead.status, JobStatus.DEAD)
        self.assertEqual(len(broker.dead_letters()), 1)

    def test_empty_dequeue_returns_none(self) -> None:
        broker = InMemoryBroker()
        self.assertIsNone(broker.dequeue())


class TaskRegistryContractTest(unittest.TestCase):
    def test_registered_tasks_include_core_handlers(self) -> None:
        tasks = registered_tasks()
        self.assertIn("index_knowledge", tasks)
        self.assertIn("generate_report", tasks)
        self.assertIn("batch_grade", tasks)
        self.assertIn("compute_embeddings", tasks)

    def test_task_handler_returns_result(self) -> None:
        handler = get_task_handler("index_knowledge")
        self.assertIsNotNone(handler)
        assert handler is not None
        context = build_application_services()
        result = handler({"course_id": "python-backend"}, context)
        self.assertEqual(result["status"], "indexed")
        self.assertEqual(result["course_id"], "python-backend")


class WorkerContractTest(unittest.TestCase):
    def test_worker_processes_and_completes_job(self) -> None:
        broker = InMemoryBroker()
        broker.enqueue("index_knowledge", {"course_id": "python-backend"})
        context = build_application_services()
        worker = Worker(broker, context)

        processed = worker.run_batch(max_jobs=10)
        self.assertEqual(processed, 1)

        # No more jobs
        self.assertEqual(worker.run_batch(max_jobs=10), 0)

    def test_worker_handles_unknown_task(self) -> None:
        broker = InMemoryBroker()
        job = broker.enqueue("nonexistent_task", {})
        context = build_application_services()
        worker = Worker(broker, context)
        worker.process_one()

        failed = broker.get_job(job.job_id)
        assert failed is not None
        self.assertIn("Unknown task", failed.error or "")

    def test_worker_processes_multiple_jobs(self) -> None:
        broker = InMemoryBroker()
        broker.enqueue("index_knowledge", {"course_id": "c1"})
        broker.enqueue("generate_report", {"report_type": "student", "target_id": "s1"})
        broker.enqueue("batch_grade", {"submission_ids": ["sub-1", "sub-2"]})

        context = build_application_services()
        worker = Worker(broker, context)
        processed = worker.run_batch()
        self.assertEqual(processed, 3)


class JobApiContractTest(unittest.TestCase):
    def test_submit_and_query_job(self) -> None:
        api = EduAgentApi(build_application_services())
        submit_response = api.submit_job(
            JobSubmitRequest(task_name="index_knowledge", payload={"course_id": "python-backend"})
        )
        self.assertTrue(submit_response.job_id.startswith("job-"))
        self.assertEqual(submit_response.status, "pending")

        status_response = api.job_status(submit_response.job_id)
        self.assertEqual(status_response.task_name, "index_knowledge")


if __name__ == "__main__":
    unittest.main()
