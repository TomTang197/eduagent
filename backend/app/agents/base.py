from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentTrace:
    agent_name: str
    request_id: str
    steps: list[str]
