"""Runtime-derived local implementation status. No credential inspection or networking."""


def implementation_report(mode, database, allow_external=False):
    return {
        "scope": "Local implementation status; provider integrations remain disconnected.",
        "external_connections_allowed": allow_external,
        "model_connected": False,
        "cloud_connected": False,
        "access_mode": mode,
        "database": database,
        "capabilities": [
            {"id": "access", "title": "Bearer access and roles", "status": "active locally" if mode == "bearer" else "available, not enabled", "detail": "Operator-pinned public key, issuer/audience/expiry checks, server-side roles and separate review authorship. No identity-provider sign-in or key rotation integration.", "next": "Configure a trusted public key and local test identities; independently review before any external identity integration."},
            {"id": "database", "title": "Persistent database and recovery", "status": "SQLite active" if database == "sqlite" else "PostgreSQL selected", "detail": "Transactional local persistence, actor attribution and a disposable SQLite recovery rehearsal covering every user table and sequence state. PostgreSQL runtime/recovery remain unverified.", "next": "Use Recovery verification below for local evidence; separately validate the PostgreSQL driver, engine, migration and recovery."},
            {"id": "ai", "title": "AI provider", "status": "disconnected", "detail": "Existing deterministic evidence and abstention contract remains active. No model inference.", "next": "Choose a provider and representative evaluation dataset before connecting."},
            {"id": "cloud", "title": "Read-only cloud source", "status": "disconnected", "detail": "Existing generated Azure/AWS/GCP connector contracts remain active. No cloud accounts queried.", "next": "Identify an approved account, metadata scope and read-only role before implementing a vendor adapter."},
            {"id": "evaluation", "title": "Participant evaluation analysis", "status": "available locally", "detail": "Import a bounded fictional-task CSV, validate and compute private aggregates without storing rows. No actual sessions are claimed.", "next": "Run consented sessions and review disclosure before sharing results."},
            {"id": "experience", "title": "Accessibility and devices", "status": "sampled checks only", "detail": "Responsive layout and programmatic interactions are sampled; full manual and physical-device acceptance remains open.", "next": "Complete keyboard, screen-reader and representative device review."},
            {"id": "ci", "title": "Hosted quality and deployment", "status": "external validation pending", "detail": "Local tests are executable. The recorded hosted billing/spending-limit condition has not been rechecked.", "next": "Confirm account status, rerun hosted CI and validate deployment/recovery."},
            {"id": "acceptance", "title": "Independent review and enterprise pilot", "status": "pending", "detail": "A content-bound selected-source review package and unassessed gate checklist are available. No independent approval or enterprise outcome is recorded.", "next": "Download the reviewer package below, appoint a qualified reviewer and sponsor, then agree findings and pilot scope."},
        ],
    }

