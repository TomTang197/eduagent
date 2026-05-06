from __future__ import annotations

from dataclasses import dataclass

from app.domain.models import new_id


@dataclass(frozen=True)
class KnowledgeGap:
    gap_id: str
    course_id: str
    question: str
    confidence: float
    status: str = "open"


class KnowledgeGapService:
    def __init__(self) -> None:
        self._gaps: list[KnowledgeGap] = []

    def create_gap(self, course_id: str, question: str, confidence: float) -> KnowledgeGap:
        gap = KnowledgeGap(
            gap_id=new_id("gap"),
            course_id=course_id,
            question=question,
            confidence=confidence,
        )
        self._gaps.append(gap)
        return gap

    def list_open_gaps(self) -> list[KnowledgeGap]:
        return [gap for gap in self._gaps if gap.status == "open"]
