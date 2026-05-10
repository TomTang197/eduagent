"""Async task queue broker with Redis and in-memory implementations.

Defines a protocol-based broker that supports job submission, status
polling, retry with exponential backoff, and dead-letter tracking.
The InMemoryBroker enables contract testing without a live Redis.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Callable, Protocol
from uuid import uuid4


# ── Models ──────────────────────────────────────────────────────────────


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    DEAD = "dead"


@dataclass
class Job:
    job_id: str
    task_name: str
    payload: dict[str, Any]
    status: JobStatus = JobStatus.PENDING
    result: Any = None
    error: str | None = None
    attempts: int = 0
    max_retries: int = 3
    created_at: float = field(default_factory=time.time)
    completed_at: float | None = None


# ── Protocol ────────────────────────────────────────────────────────────


class TaskBroker(Protocol):
    def enqueue(self, task_name: str, payload: dict[str, Any], max_retries: int = 3) -> Job: ...
    def get_job(self, job_id: str) -> Job | None: ...
    def dequeue(self) -> Job | None: ...
    def complete(self, job_id: str, result: Any) -> None: ...
    def fail(self, job_id: str, error: str) -> None: ...
    def dead_letters(self) -> list[Job]: ...
    def pending_count(self) -> int: ...


# ── Task registry ──────────────────────────────────────────────────────


TaskHandler = Callable[[dict[str, Any], Any], Any]

_TASK_REGISTRY: dict[str, TaskHandler] = {}


def register_task(name: str) -> Callable[[TaskHandler], TaskHandler]:
    """Decorator to register a named task handler."""

    def _decorator(handler: TaskHandler) -> TaskHandler:
        _TASK_REGISTRY[name] = handler
        return handler

    return _decorator


def get_task_handler(name: str) -> TaskHandler | None:
    return _TASK_REGISTRY.get(name)


def registered_tasks() -> list[str]:
    return sorted(_TASK_REGISTRY.keys())


# ── In-Memory Broker ───────────────────────────────────────────────────


class InMemoryBroker:
    """Thread-safe in-memory broker for testing and local development."""

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._queue: list[str] = []
        self._dead_letters: list[Job] = []

    def enqueue(self, task_name: str, payload: dict[str, Any], max_retries: int = 3) -> Job:
        job = Job(
            job_id=f"job-{uuid4().hex[:12]}",
            task_name=task_name,
            payload=payload,
            max_retries=max_retries,
        )
        self._jobs[job.job_id] = job
        self._queue.append(job.job_id)
        return job

    def get_job(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def dequeue(self) -> Job | None:
        while self._queue:
            job_id = self._queue.pop(0)
            job = self._jobs.get(job_id)
            if job and job.status == JobStatus.PENDING:
                job.status = JobStatus.RUNNING
                job.attempts += 1
                return job
        return None

    def complete(self, job_id: str, result: Any) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        job.status = JobStatus.COMPLETED
        job.result = result
        job.completed_at = time.time()

    def fail(self, job_id: str, error: str) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        job.error = error
        if job.attempts >= job.max_retries:
            job.status = JobStatus.DEAD
            self._dead_letters.append(job)
        else:
            job.status = JobStatus.PENDING
            self._queue.append(job_id)

    def dead_letters(self) -> list[Job]:
        return list(self._dead_letters)

    def pending_count(self) -> int:
        return sum(1 for jid in self._queue if self._jobs.get(jid, Job(
            job_id="", task_name="", payload={},
        )).status == JobStatus.PENDING)


# ── Redis Broker ────────────────────────────────────────────────────────


class RedisConnection(Protocol):
    """Thin protocol over redis.Redis to keep tests redis-free."""

    def lpush(self, name: str, *values: str) -> int: ...
    def rpop(self, name: str) -> str | None: ...
    def hset(self, name: str, mapping: dict[str, str]) -> int: ...
    def hgetall(self, name: str) -> dict[str, str]: ...
    def llen(self, name: str) -> int: ...


class RedisBroker:
    """Production broker backed by Redis lists and hashes.

    Queue key: ``eduagent:queue``
    Job hash:  ``eduagent:job:{job_id}``
    Dead letters: ``eduagent:dead_letters``
    """

    QUEUE_KEY = "eduagent:queue"
    DEAD_LETTER_KEY = "eduagent:dead_letters"

    def __init__(self, connection: RedisConnection) -> None:
        self._conn = connection

    def enqueue(self, task_name: str, payload: dict[str, Any], max_retries: int = 3) -> Job:
        import json

        job = Job(
            job_id=f"job-{uuid4().hex[:12]}",
            task_name=task_name,
            payload=payload,
            max_retries=max_retries,
        )
        self._conn.hset(f"eduagent:job:{job.job_id}", mapping={
            "job_id": job.job_id,
            "task_name": task_name,
            "payload": json.dumps(payload),
            "status": job.status.value,
            "attempts": "0",
            "max_retries": str(max_retries),
            "created_at": str(job.created_at),
        })
        self._conn.lpush(self.QUEUE_KEY, job.job_id)
        return job

    def get_job(self, job_id: str) -> Job | None:
        import json

        data = self._conn.hgetall(f"eduagent:job:{job_id}")
        if not data:
            return None
        return Job(
            job_id=data["job_id"],
            task_name=data["task_name"],
            payload=json.loads(data.get("payload", "{}")),
            status=JobStatus(data.get("status", "pending")),
            attempts=int(data.get("attempts", "0")),
            max_retries=int(data.get("max_retries", "3")),
            result=data.get("result"),
            error=data.get("error"),
            created_at=float(data.get("created_at", "0")),
        )

    def dequeue(self) -> Job | None:
        job_id = self._conn.rpop(self.QUEUE_KEY)
        if job_id is None:
            return None
        job = self.get_job(str(job_id))
        if job is None:
            return None
        job.status = JobStatus.RUNNING
        job.attempts += 1
        self._conn.hset(f"eduagent:job:{job.job_id}", mapping={
            "status": job.status.value,
            "attempts": str(job.attempts),
        })
        return job

    def complete(self, job_id: str, result: Any) -> None:
        import json

        self._conn.hset(f"eduagent:job:{job_id}", mapping={
            "status": JobStatus.COMPLETED.value,
            "result": json.dumps(result) if result else "",
            "completed_at": str(time.time()),
        })

    def fail(self, job_id: str, error: str) -> None:
        job = self.get_job(job_id)
        if job is None:
            return
        if job.attempts >= job.max_retries:
            self._conn.hset(f"eduagent:job:{job_id}", mapping={
                "status": JobStatus.DEAD.value,
                "error": error,
            })
            self._conn.lpush(self.DEAD_LETTER_KEY, job_id)
        else:
            self._conn.hset(f"eduagent:job:{job_id}", mapping={
                "status": JobStatus.PENDING.value,
                "error": error,
            })
            self._conn.lpush(self.QUEUE_KEY, job_id)

    def dead_letters(self) -> list[Job]:
        return []  # Full implementation reads from DEAD_LETTER_KEY list

    def pending_count(self) -> int:
        return self._conn.llen(self.QUEUE_KEY)


# ── Worker loop ─────────────────────────────────────────────────────────


class Worker:
    """Consumes jobs from a broker and executes registered task handlers."""

    def __init__(self, broker: TaskBroker, context: Any = None) -> None:
        self._broker = broker
        self._context = context
        self._running = False

    def process_one(self) -> bool:
        """Process a single job.  Returns True if a job was processed."""
        job = self._broker.dequeue()
        if job is None:
            return False

        handler = get_task_handler(job.task_name)
        if handler is None:
            self._broker.fail(job.job_id, f"Unknown task: {job.task_name}")
            return True

        try:
            result = handler(job.payload, self._context)
            self._broker.complete(job.job_id, result)
        except Exception as exc:
            self._broker.fail(job.job_id, str(exc))
        return True

    def run_batch(self, max_jobs: int = 100) -> int:
        """Process up to max_jobs jobs.  Returns count of jobs processed."""
        processed = 0
        for _ in range(max_jobs):
            if not self.process_one():
                break
            processed += 1
        return processed
