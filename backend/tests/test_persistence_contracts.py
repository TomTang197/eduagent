import unittest

from app.persistence.catalog import MigrationCatalog
from app.repositories.protocols import RepositoryManifest


class PersistenceContractTest(unittest.TestCase):
    def test_initial_postgresql_schema_covers_core_product_records(self) -> None:
        catalog = MigrationCatalog.load_default()

        self.assertEqual(catalog.current_version(), "0001_initial_core_schema")
        schema_sql = catalog.combined_sql()

        for table_name in [
            "organizations",
            "classrooms",
            "courses",
            "users",
            "audit_events",
            "knowledge_documents",
            "knowledge_chunks",
            "exam_submissions",
            "grading_reports",
            "resumes",
            "resume_reviews",
            "interview_sessions",
            "pipeline_runs",
        ]:
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", schema_sql)

        self.assertIn("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email", schema_sql)
        self.assertIn("REFERENCES organizations", schema_sql)
        self.assertIn("JSONB", schema_sql)

    def test_repository_manifest_maps_services_to_persistent_tables(self) -> None:
        manifest = RepositoryManifest.default()

        self.assertEqual(manifest.table_for("auth"), "users")
        self.assertEqual(manifest.table_for("audit"), "audit_events")
        self.assertEqual(manifest.table_for("knowledge"), "knowledge_documents")
        self.assertEqual(manifest.table_for("grading"), "grading_reports")
        self.assertEqual(manifest.table_for("resume"), "resume_reviews")
        self.assertEqual(manifest.table_for("interview"), "interview_sessions")
        self.assertEqual(manifest.table_for("pipeline"), "pipeline_runs")


if __name__ == "__main__":
    unittest.main()
