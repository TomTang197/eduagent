from __future__ import annotations

from typing import Any

from app.domain.models import AuditEvent


class AuditService:
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(
        self,
        actor_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {},
        )
        self._events.append(event)
        return event

    def list_events(self) -> list[AuditEvent]:
        return list(self._events)
