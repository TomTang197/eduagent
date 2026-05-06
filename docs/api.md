# API Overview

## Health

- `GET /health`: service status.

## Authentication

- `POST /auth/login`: exchange credentials for tokens.
- `POST /auth/refresh`: refresh an access token.

## Knowledge

- `POST /knowledge/documents`: upload or register course material.
- `POST /qa/answer`: stream a citation-aware answer.

## Grading

- `POST /grading/submissions`: submit answers.
- `POST /grading/reviews/{submission_id}`: record teacher review.

## Resume

- `POST /resumes/reviews`: create a resume review.

## Interview

- `POST /interviews`: start an interview session.

## Pipelines

- `POST /pipelines/run`: run a multi-agent pipeline.
