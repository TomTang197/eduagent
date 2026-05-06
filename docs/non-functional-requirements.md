# Non-Functional Requirements

## Reliability

- API health checks must expose service readiness.
- Async tasks must be idempotent where possible.
- Failed report generation must be retryable.

## Performance

- Streaming answer first-token latency target: under five seconds in normal conditions.
- Report generation target: under sixty seconds for standard inputs.
- Batch grading must run asynchronously and avoid blocking API workers.

## Security

- Secrets must never be committed.
- Sensitive files require authorization before signed URL generation.
- Prompt injection defenses must be applied before retrieved content enters prompts.

## Observability

- Logs must include request identifiers and actor identifiers where available.
- Metrics must track model latency, retrieval latency, task failures, and token usage.
- Audit logs must be immutable through normal user flows.
