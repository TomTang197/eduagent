# Architecture

EduAgent uses a monorepo with backend services, frontend clients, worker processes, infrastructure assets, evaluation assets, and documentation.

## Backend Layers

- `api`: HTTP routes and request validation.
- `core`: configuration, security, RBAC, audit primitives, and shared policies.
- `domain`: role, permission, document, grading, resume, interview, and pipeline models.
- `services`: application services for files, knowledge, audit, and tasks.
- `agents`: bounded agent implementations and orchestration flows.
- `evals`: quality gates and evaluation utilities.

## Data Stores

- PostgreSQL stores transactional records and metadata.
- Redis stores queues, rate limits, cache entries, and conversation summaries.
- Milvus stores vector embeddings for course knowledge.
- MinIO stores uploaded files and generated reports.
- Judge0 executes code-question submissions behind a controlled service boundary.
