## Learned User Preferences

- Reply to the user in Chinese, while keeping EduAgent engineering assets in English.
- For EduAgent, keep code, comments, filenames, API/schema names, logs, tests, and docs in English.
- Do not edit attached production plan files during implementation unless explicitly asked.
- Do not commit or push EduAgent changes unless explicitly asked.
- When independent workstreams make sense, use parallel multitask or subagent runs instead of serializing everything.

## Learned Workspace Facts

- EduAgent is a production-oriented FastAPI and Vue 3 monorepo.
- `make verify` is the primary project verification command and covers backend tests, frontend API validation, English asset checks, and project asset verification.
- Backend work follows dependency-light TDD contracts, preferring protocols, dependency injection, and small adapters before adding heavyweight infrastructure dependencies.
- Persistence is being integrated toward PostgreSQL through SQL migrations, a migration runner boundary, `SqlCommand`/`SqlExecutor`, and repository adapters.
- Repository and service integration tests should not require a live PostgreSQL database; use fake executors or in-memory paths for lightweight verification.
- RAG usage is implemented under `backend/app/rag/` (pipeline, retrieval, and LLM client adapters) and is wired into knowledge-related services with contract-style tests.
