from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class WorkerTask:
    name: str
    handler: Callable[[], str]


def index_knowledge_task() -> str:
    return "knowledge_indexing_scheduled"


def generate_report_task() -> str:
    return "report_generation_scheduled"


TASKS = [
    WorkerTask(name="index_knowledge", handler=index_knowledge_task),
    WorkerTask(name="generate_report", handler=generate_report_task),
]


if __name__ == "__main__":
    for task in TASKS:
        print(f"{task.name}:{task.handler()}")
