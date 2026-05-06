## Learned User Preferences

- Reply to the user in Chinese, while keeping all EduAgent engineering assets in English.
- For EduAgent, keep code, comments, filenames, API and schema names, logs, tests, and docs in English.
- Do not edit the production plan file during implementation unless the user explicitly asks.
- Do not commit or push EduAgent changes unless the user explicitly asks.

## Learned Workspace Facts

- EduAgent is a production-oriented FastAPI and Vue 3 monorepo with backend, frontend, workers, infrastructure, evals, and docs areas.
- `make verify` is the primary project verification command and includes backend tests, frontend API validation, English asset checks, and project asset verification.
- The backend is developed with dependency-light TDD contracts, using protocols and small adapters before adding heavyweight infrastructure dependencies.
- Persistence work is moving toward PostgreSQL through packaged SQL migrations, a migration runner boundary, and repository boundary abstractions that do not require a live database for tests.
