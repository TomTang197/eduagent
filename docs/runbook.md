# Operations Runbook

## Local Verification

```bash
make verify
```

## Service Startup

```bash
docker compose up --build
```

## Database Setup

```bash
make migration-status
make migrate
make seed
```

`make seed` uses `EDUAGENT_SEED_ADMIN_PASSWORD` for the local admin password. Use a deployment secret manager for non-local environments.

Set `EDUAGENT_SERVICE_BACKEND=postgres` when the API should use PostgreSQL-backed repositories. Keep `memory` for lightweight local contract runs.

## RAG Runtime

Set `RAG_ENABLED=true` and provide `LLM_API_KEY` to route QA answers through the runtime RAG pipeline. The default provider is `deepseek` with `LLM_MODEL=deepseek-chat` and `LLM_ENDPOINT=https://api.deepseek.com/chat/completions`.

If `RAG_ENABLED=true` but `LLM_API_KEY` is empty, the API keeps the local citation-backed QA fallback. This keeps local development and contract tests deterministic without external model calls.

## Common Incidents

### High Model Latency

1. Check model provider status.
2. Inspect request traces for retrieval or rerank bottlenecks.
3. Enable fallback model routing if configured.

### Queue Backlog

1. Check worker health.
2. Inspect Redis queue length.
3. Scale worker replicas or pause new batch jobs.

### File Access Denied Spikes

1. Review recent role or class membership changes.
2. Query audit logs by actor and resource type.
3. Confirm signed URL generation policy.
