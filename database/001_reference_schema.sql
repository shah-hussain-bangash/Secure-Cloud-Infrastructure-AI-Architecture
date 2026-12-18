-- PostgreSQL target contract v1. Uses the portable subset so the same DDL
-- can be rehearsed locally with SQLite. Not an in-place upgrade.
-- The app remains on SQLite; deploy only to a disposable empty target.
CREATE TABLE demo_case (
    id TEXT PRIMARY KEY NOT NULL,
    event_id TEXT NOT NULL,
    note TEXT NOT NULL CHECK (length(trim(note)) BETWEEN 1 AND 500),
    state TEXT NOT NULL CHECK (state IN ('IN_REVIEW','APPROVED_DEMO','RETURNED_DEMO')),
    created_at TEXT NOT NULL
);

CREATE TABLE demo_history (
    id BIGINT PRIMARY KEY NOT NULL CHECK (id > 0),
    case_id TEXT NOT NULL REFERENCES demo_case(id),
    kind TEXT NOT NULL CHECK (kind IN ('created','demo_review')),
    detail TEXT NOT NULL,
    at TEXT NOT NULL
);

CREATE TABLE demo_draft (
    case_id TEXT NOT NULL REFERENCES demo_case(id),
    revision INTEGER NOT NULL CHECK (revision > 0),
    body TEXT NOT NULL CHECK (length(trim(body)) > 0),
    state TEXT NOT NULL CHECK (state IN ('PENDING_DEMO','SUPERSEDED','INSUFFICIENT_EVIDENCE','ACCEPTED_DEMO','RETURNED_DEMO')),
    created_at TEXT NOT NULL,
    PRIMARY KEY (case_id, revision)
);

CREATE TABLE demo_draft_decision (
    case_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('accepted_demo','returned_demo')),
    rationale TEXT NOT NULL CHECK (length(trim(rationale)) BETWEEN 1 AND 500),
    at TEXT NOT NULL,
    PRIMARY KEY (case_id, revision),
    FOREIGN KEY (case_id, revision) REFERENCES demo_draft(case_id, revision)
);

CREATE INDEX ix_history_case ON demo_history(case_id, id);
CREATE INDEX ix_case_state ON demo_case(state);
CREATE INDEX ix_draft_case_state ON demo_draft(case_id, state);
