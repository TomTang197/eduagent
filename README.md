# EduAgent

EduAgent is a production-oriented AI-native learning assistant platform for IT education providers. It combines retrieval augmented generation, human-in-the-loop grading, resume review, simulated interviews, and multi-agent orchestration.

## Core Capabilities

- Role-based access control for students, teachers, and administrators.
- Course knowledge ingestion with hybrid retrieval and citation-aware answers.
- Exam grading with objective, subjective, and code-question tracks.
- Resume review with six-dimension diagnostics and actionable suggestions.
- Simulated interview flows backed by a state-machine style agent.
- Multi-agent pipelines for interview preparation and code-assignment coaching.
- Audit logs, file access controls, evaluation gates, and deployment assets.

## Development Standard

All engineering assets use English: source code, comments, API contracts, database schema, logs, metrics, tests, documentation, branch names, and commit messages. Localized learner-facing content should live in explicit locale resources.

## Quick Start

```bash
make test
make verify
```

Use `docker compose up --build` when infrastructure services are required.

## Database Runtime

```bash
make migration-status
make migrate
make seed
```

The seed command reads `EDUAGENT_SEED_ADMIN_PASSWORD` for local demo data. Do not use the example value outside local development.

Set `EDUAGENT_SERVICE_BACKEND=postgres` to build the API service graph with PostgreSQL-backed repositories. The default `memory` backend keeps local contract tests lightweight.
