from __future__ import annotations

from typing import Any

from app.domain.models import AuditEvent
from app.repositories.protocols import AuditEventRepository


class AuditService:
    def __init__(self, event_repository: AuditEventRepository | None = None) -> None:
        self._event_repository = event_repository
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
        if self._event_repository is not None:
            self._event_repository.append(event)
        return event

    def list_events(self) -> list[AuditEvent]:
        return list(self._events)
