"""Registered task handlers for the EduAgent worker queue.

Each task is a function decorated with @register_task that accepts
a payload dict and returns a result.  Tasks are discovered automatically
by the Worker when it dequeues a job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.queue.broker import register_task

if TYPE_CHECKING:
    from app.api.container import ApplicationServices


@register_task("index_knowledge")
def index_knowledge_task(payload: dict[str, Any], context: ApplicationServices) -> dict[str, Any]:
    """Re-index knowledge documents for a given course.

    Expected payload: {"course_id": str}
    """
    course_id = payload.get("course_id", "unknown")
    # In production, this would grab the documents for course_id from document_repository
    # and call context.knowledge._vector_store.index(chunks)
    # Since KnowledgeService handles this internally for now on ingest_document, 
    # we just simulate the pipeline refresh.
    if hasattr(context.qa_agent, "_rag_pipeline") and context.qa_agent._rag_pipeline:
        context.qa_agent._rag_pipeline.refresh_from_knowledge_service(context.knowledge)
    return {"status": "indexed", "course_id": course_id}


@register_task("generate_report")
def generate_report_task(payload: dict[str, Any], context: ApplicationServices) -> dict[str, Any]:
    """Generate a cohort or student report.

    Expected payload: {"report_type": str, "target_id": str}
    """
    report_type = payload.get("report_type", "cohort")
    target_id = payload.get("target_id", "unknown")
    # Placeholder for actual report generation logic, potentially saving to object_store
    return {"status": "generated", "report_type": report_type, "target_id": target_id}


@register_task("batch_grade")
def batch_grade_task(payload: dict[str, Any], context: ApplicationServices) -> dict[str, Any]:
    """Grade a batch of submissions asynchronously.

    Expected payload: {"submission_ids": list[str]}
    """
    submission_ids = payload.get("submission_ids", [])
    # Placeholder for iterating submission_ids and calling context.grading_agent.grade_submission
    return {"status": "graded", "count": len(submission_ids)}


@register_task("compute_embeddings")
def compute_embeddings_task(payload: dict[str, Any], context: ApplicationServices) -> dict[str, Any]:
    """Compute embeddings for newly ingested documents.

    Expected payload: {"document_ids": list[str]}
    """
    document_ids = payload.get("document_ids", [])
    # Placeholder for fetching docs and embedding them
    return {"status": "embedded", "count": len(document_ids)}
