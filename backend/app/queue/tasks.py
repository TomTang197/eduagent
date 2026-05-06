"""Registered task handlers for the EduAgent worker queue.

Each task is a function decorated with @register_task that accepts
a payload dict and returns a result.  Tasks are discovered automatically
by the Worker when it dequeues a job.
"""

from __future__ import annotations

from typing import Any

from app.queue.broker import register_task


@register_task("index_knowledge")
def index_knowledge_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Re-index knowledge documents for a given course.

    Expected payload: {"course_id": str}
    """
    course_id = payload.get("course_id", "unknown")
    # In production: call KnowledgeService.export_chunks() → MilvusVectorStore.index()
    return {"status": "indexed", "course_id": course_id}


@register_task("generate_report")
def generate_report_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Generate a cohort or student report.

    Expected payload: {"report_type": str, "target_id": str}
    """
    report_type = payload.get("report_type", "cohort")
    target_id = payload.get("target_id", "unknown")
    return {"status": "generated", "report_type": report_type, "target_id": target_id}


@register_task("batch_grade")
def batch_grade_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Grade a batch of submissions asynchronously.

    Expected payload: {"submission_ids": list[str]}
    """
    submission_ids = payload.get("submission_ids", [])
    return {"status": "graded", "count": len(submission_ids)}


@register_task("compute_embeddings")
def compute_embeddings_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Compute embeddings for newly ingested documents.

    Expected payload: {"document_ids": list[str]}
    """
    document_ids = payload.get("document_ids", [])
    return {"status": "embedded", "count": len(document_ids)}
