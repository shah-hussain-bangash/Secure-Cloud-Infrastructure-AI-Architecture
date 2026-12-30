"""Runtime-derived local implementation status. No credential inspection or networking."""
from pathlib import Path
from .capability_evidence import load_capability_evidence
from scripts.environment_check import audit_environment


def environment_status():
    """Expose version metadata only; never run tests or inspect configuration."""
    try:
        report = audit_environment()
    except (OSError, UnicodeError):
        return {"available": False, "reference_environment_matches": False,
                "note": "Environment comparison unavailable. Inspect the local requirements file.",
                "tests_executed": False, "hosted_ci_verified": False}
    # Do not expose unsupported source lines, local paths or exception details.
    return {"available": True, "python": report["python"], "packages": report["packages"],
            "unsupported_requirement_count": len(report["unsupported_requirement_lines"]),
            "reference_environment_matches": report["reference_environment_matches"],
            "scope": report["scope"], "tests_executed": False, "hosted_ci_verified": False}


def implementation_report(mode, database, allow_external=False, workspace_bound=False):
    return {
        "scope": "Local implementation status; provider integrations remain disconnected.",
        "external_connections_allowed": allow_external,
        "model_connected": False,
        "cloud_connected": False,
        "access_mode": mode,
        "database": database,
        "workspace_binding_enforced": workspace_bound,
        "environment": environment_status(),
        "recorded_evidence": load_capability_evidence(Path(__file__).resolve().parents[1]),
        "capabilities": [
            {"id": "access", "title": "Bearer access and roles", "status": "active locally" if mode == "bearer" else "available, not enabled", "detail": "Operator-pinned public key, issuer/audience/expiry checks, server-side roles and separate review authorship. No identity-provider sign-in or key rotation integration.", "next": "Configure a trusted public key and local test identities; independently review before any external identity integration."},
            {"id": "database", "title": "Persistent database and recovery", "status": "SQLite active" if database == "sqlite" else "PostgreSQL selected", "detail": "Transactional local persistence, actor attribution and a disposable SQLite recovery rehearsal covering every user table and sequence state. The isolated PostgreSQL laboratory checks engine, migration, retries and dump/restore; inspect source-bound R04 evidence. Dashboard recovery remains SQLite-only.", "next": "Inspect R04 in Development delivery; run Recovery verification for a disposable SQLite rehearsal."},
            {"id": "ai", "title": "AI provider", "status": "disconnected", "detail": "Deterministic evidence and abstention contracts plus bounded offline reply comparison are available. Imported costs/timings stay unverified; no model inference.", "next": "Use Offline AI evaluation for generated contract checks; select an authorized model and representative dataset before live evaluation."},
            {"id": "cloud", "title": "Read-only cloud source", "status": "disconnected", "detail": "Generated Azure/AWS/GCP contracts and offline snapshot comparison are available against fictional planning. No cloud accounts are queried.", "next": "Identify an approved account, metadata scope and read-only role before implementing a vendor adapter."},
            {"id": "evaluation", "title": "Participant evaluation analysis", "status": "available locally", "detail": "Import a bounded fictional-task CSV, validate and compute private aggregates without storing rows. No actual sessions are claimed.", "next": "Run consented sessions and review disclosure before sharing results."},
            {"id": "experience", "title": "Accessibility and devices", "status": "sampled checks only", "detail": "Responsive layout and programmatic interactions are sampled; full manual and physical-device acceptance remains open.", "next": "Complete keyboard, screen-reader and representative device review."},
            {"id": "ci", "title": "Local quality and hosted validation", "status": "recorded CI; OS gate blocked", "detail": "Revision-bound application, browser and container checks passed. The recorded OS release gate failed. This API does not query GitHub or execute tests; see the dated capability evidence register.", "next": "Review the linked results and resolve release blockers. Passing local or hosted checks never grants deployment approval."},
            {"id": "acceptance", "title": "Independent review and enterprise pilot", "status": "pending", "detail": "A content-bound selected-source review package and unassessed gate checklist are available. No independent approval or enterprise outcome is recorded.", "next": "Download the reviewer package below, appoint a qualified reviewer and sponsor, then agree findings and pilot scope."},
        ],
    }
