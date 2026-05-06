CREATE TABLE IF NOT EXISTS organizations (
    organization_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS classrooms (
    classroom_id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations (organization_id),
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS courses (
    course_id TEXT PRIMARY KEY,
    classroom_id TEXT NOT NULL REFERENCES classrooms (classroom_id),
    title TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations (organization_id),
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    classroom_ids JSONB NOT NULL DEFAULT '[]'::JSONB,
    course_ids JSONB NOT NULL DEFAULT '[]'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users (email);
CREATE INDEX IF NOT EXISTS idx_users_organization_id ON users (organization_id);

CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL REFERENCES users (user_id),
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_events_actor_id ON audit_events (actor_id);
CREATE INDEX IF NOT EXISTS idx_audit_events_resource ON audit_events (resource_type, resource_id);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    document_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses (course_id),
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    chunk_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES knowledge_documents (document_id),
    course_id TEXT NOT NULL REFERENCES courses (course_id),
    text TEXT NOT NULL,
    position INTEGER NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_course_id ON knowledge_chunks (course_id);

CREATE TABLE IF NOT EXISTS exam_submissions (
    submission_id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES users (user_id),
    course_id TEXT NOT NULL REFERENCES courses (course_id),
    answers JSONB NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS grading_reports (
    report_id TEXT PRIMARY KEY,
    submission_id TEXT NOT NULL REFERENCES exam_submissions (submission_id),
    teacher_id TEXT REFERENCES users (user_id),
    score NUMERIC NOT NULL,
    max_score NUMERIC NOT NULL,
    status TEXT NOT NULL,
    feedback JSONB NOT NULL DEFAULT '[]'::JSONB,
    weak_points JSONB NOT NULL DEFAULT '[]'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS resumes (
    resume_id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL REFERENCES users (user_id),
    file_name TEXT NOT NULL,
    text TEXT NOT NULL,
    authorized_teacher_ids JSONB NOT NULL DEFAULT '[]'::JSONB,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS resume_reviews (
    review_id TEXT PRIMARY KEY,
    resume_id TEXT NOT NULL REFERENCES resumes (resume_id),
    target_role TEXT NOT NULL,
    dimensions JSONB NOT NULL,
    suggestions JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_sessions (
    session_id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES users (user_id),
    target_role TEXT NOT NULL,
    resume_summary TEXT NOT NULL,
    state TEXT NOT NULL,
    asked_questions JSONB NOT NULL DEFAULT '[]'::JSONB,
    answers JSONB NOT NULL DEFAULT '[]'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id TEXT PRIMARY KEY,
    actor_id TEXT REFERENCES users (user_id),
    intent TEXT NOT NULL,
    payload JSONB NOT NULL,
    complexity_score INTEGER NOT NULL,
    status TEXT NOT NULL,
    steps JSONB NOT NULL DEFAULT '[]'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
