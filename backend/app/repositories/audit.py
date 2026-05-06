from __future__ import annotations

from typing import Any

from app.domain.models import AuditEvent
from app.persistence.sql import SqlCommand, SqlExecutor


class PostgresAuditEventRepository:
    def __init__(self, executor: SqlExecutor) -> None:
        self._executor = executor

    def append(self, event: AuditEvent) -> None:
        command = SqlCommand(
            statement="""
INSERT INTO audit_events (
    event_id,
    actor_id,
    action,
    resource_type,
    resource_id,
    metadata,
    created_at
) VALUES ($1, $2, $3, $4, $5, $6, $7)
""".strip(),
            parameters=(
                event.event_id,
                event.actor_id,
                event.action,
                event.resource_type,
                event.resource_id,
                event.metadata,
                event.created_at,
            ),
        )
        self._executor.execute(command)

    def list_for_resource(self, resource_type: str, resource_id: str) -> list[AuditEvent]:
        command = SqlCommand(
            statement="""
SELECT event_id, actor_id, action, resource_type, resource_id, metadata, created_at
FROM audit_events
WHERE resource_type = $1 AND resource_id = $2
ORDER BY created_at ASC
""".strip(),
            parameters=(resource_type, resource_id),
        )
        return [self._map_event(row) for row in self._executor.fetch_all(command)]

    def _map_event(self, row: dict[str, Any]) -> AuditEvent:
        return AuditEvent(
            event_id=str(row["event_id"]),
            actor_id=str(row["actor_id"]),
            action=str(row["action"]),
            resource_type=str(row["resource_type"]),
            resource_id=str(row["resource_id"]),
            metadata=dict(row.get("metadata") or {}),
            created_at=row["created_at"],
        )
