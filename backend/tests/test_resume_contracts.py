import unittest

from app.agents.resume_agent import ResumeAgent
from app.services.resume_repository import ResumeRepository


class ResumeContractTest(unittest.TestCase):
    def test_resume_review_is_private_and_deletable(self) -> None:
        repository = ResumeRepository()
        record = repository.save_resume(
            owner_id="student-1",
            file_name="backend-resume.pdf",
            text="Built a FastAPI API and improved grading throughput by 40%.",
            authorized_teacher_ids=["teacher-1"],
        )

        self.assertTrue(repository.can_access(record.resume_id, requester_id="student-1"))
        self.assertTrue(repository.can_access(record.resume_id, requester_id="teacher-1"))
        self.assertFalse(repository.can_access(record.resume_id, requester_id="teacher-2"))

        review = ResumeAgent().review_resume(
            resume_id=record.resume_id,
            text=record.text,
            target_role="Backend Developer",
        )

        self.assertEqual(len(review.dimensions), 6)
        self.assertTrue(all(suggestion.source_excerpt for suggestion in review.suggestions))

        repository.delete_resume(record.resume_id, requester_id="student-1")
        self.assertIsNone(repository.get_resume(record.resume_id))


if __name__ == "__main__":
    unittest.main()
