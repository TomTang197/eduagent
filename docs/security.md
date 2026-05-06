# Security Model

## Data Classification

- Public: product documentation and general course metadata.
- Internal: prompts, evaluation datasets, operational metrics, and runbooks.
- Restricted: resumes, exam submissions, interview transcripts, reports, and audit logs.

## Controls

- Use RBAC checks before every restricted operation.
- Use signed URLs instead of direct object storage paths.
- Record audit events for authentication, file access, teacher review, and configuration changes.
- Keep prompt templates versioned and reviewable.
- Store localized learner content separately from source code.

## Prompt Injection Mitigation

- Treat retrieved documents and user uploads as untrusted text.
- Strip executable instructions from retrieval context when used as evidence.
- Keep system instructions separate from user and document content.
- Log retrieved context identifiers for review without exposing secrets.
