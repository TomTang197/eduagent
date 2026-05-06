from __future__ import annotations

from dataclasses import dataclass

from app.domain.models import new_id


@dataclass(frozen=True)
class ResumeRecord:
    resume_id: str
    owner_id: str
    file_name: str
    text: str
    authorized_teacher_ids: list[str]


class ResumeRepository:
    def __init__(self) -> None:
        self._records: dict[str, ResumeRecord] = {}

    def save_resume(
        self,
        owner_id: str,
        file_name: str,
        text: str,
        authorized_teacher_ids: list[str],
    ) -> ResumeRecord:
        record = ResumeRecord(
            resume_id=new_id("resume"),
            owner_id=owner_id,
            file_name=file_name,
            text=text,
            authorized_teacher_ids=authorized_teacher_ids,
        )
        self._records[record.resume_id] = record
        return record

    def get_resume(self, resume_id: str) -> ResumeRecord | None:
        return self._records.get(resume_id)

    def can_access(self, resume_id: str, requester_id: str) -> bool:
        record = self._records.get(resume_id)
        if record is None:
            return False
        return requester_id == record.owner_id or requester_id in record.authorized_teacher_ids

    def delete_resume(self, resume_id: str, requester_id: str) -> None:
        record = self._records.get(resume_id)
        if record is None:
            return
        if requester_id != record.owner_id:
            raise PermissionError("Only the owner can delete a resume")
        del self._records[resume_id]
