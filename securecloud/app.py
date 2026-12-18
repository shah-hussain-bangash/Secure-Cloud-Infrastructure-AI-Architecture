"""Local-only synthetic portfolio application. No external integrations or administration."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "fixtures" / "campus-demo.json"

class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str
    asset_id: str
    source_ref: str
    category: Literal["posture-review", "compliance-review", "source-freshness"]
    severity_label: Literal["informational", "review"]
    observed_at: datetime
    classification: Literal["synthetic"]

class CaseInput(BaseModel):
    event_id: str
    note: str = Field(min_length=1, max_length=500)

class ReviewInput(BaseModel):
    decision: Literal["approved", "returned"]
    rationale: str = Field(min_length=1, max_length=500)

def load_fixture():
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    ids = {item["asset_id"] for item in dataset["assets"]}
    accepted = []
    seen = set()
    counts = {"accepted": 0, "duplicates": 0, "rejected": 0}
    for raw in dataset["events"]:
        try:
            event = Event.model_validate(raw)
            if event.asset_id not in ids:
                raise ValueError("Unknown synthetic asset")
        except (ValidationError, ValueError):
            counts["rejected"] += 1
            continue
        if event.event_id in seen:
            counts["duplicates"] += 1
            continue
        seen.add(event.event_id)
        accepted.append(event.model_dump(mode="json"))
        counts["accepted"] += 1
    return {"dataset": dataset["dataset"], "classification": "synthetic",
            "assets": dataset["assets"], "events": accepted, "intake_counts": counts}

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def create_app(db_path: Path | None = None):
    """Create an isolated demonstration database; no real identity or authorization."""
    db_path = Path(db_path or ROOT / ".local" / "demo.sqlite3")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    fixture = load_fixture()
    event_ids = {e["event_id"] for e in fixture["events"]}
    workspace = json.loads((ROOT / "fixtures" / "workspace-demo.json").read_text(encoding="utf-8"))
    @contextmanager
    def connect():
        db = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS demo_case(
            id TEXT PRIMARY KEY, event_id TEXT NOT NULL, note TEXT NOT NULL,
            state TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS demo_history(
            id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL,
            kind TEXT NOT NULL, detail TEXT NOT NULL, at TEXT NOT NULL);
        """)
    app = FastAPI(title="SecureCloud AI — Synthetic local demo", version="0.4.0")
    @app.get("/api/health")
    def health():
        return {"status":"available","environment":"synthetic-local","identity":"not implemented"}
    @app.get("/api/inventory")
    def inventory():
        return fixture
    @app.get("/api/workspace")
    def workspace_view():
        """Only the fixed synthetic scope; no external source or controls."""
        return workspace
    @app.get("/api/report")
    def report():
        """Aggregate local demo records; deliberately omit free-text notes and rationale."""
        with connect() as db:
            rows = db.execute("SELECT state, COUNT(*) AS total FROM demo_case GROUP BY state").fetchall()
            history_count = db.execute("SELECT COUNT(*) FROM demo_history").fetchone()[0]
        totals = {"IN_REVIEW": 0, "APPROVED_DEMO": 0, "RETURNED_DEMO": 0}
        totals.update({r["state"]: r["total"] for r in rows})
        return {"classification": "synthetic", "environment": "local-demo",
                "dataset": fixture["dataset"], "asset_count": len(fixture["assets"]),
                "domains": {kind: sum(a["kind"] == kind for a in fixture["assets"])
                            for kind in sorted({a["kind"] for a in fixture["assets"]})},
                "intake_counts": fixture["intake_counts"],
                "case_counts": totals, "history_count": history_count,
                "illustrative_risk_count": len(workspace["risks"]),
                "control_reference_count": len(workspace["controls"]),
                "scope_note": "Generated inventory and local demo decisions; no assurance or monitoring claim."}
    @app.get("/api/cases")
    def cases():
        with connect() as db:
            rows = db.execute("SELECT * FROM demo_case ORDER BY created_at DESC").fetchall()
            history = db.execute("SELECT * FROM demo_history ORDER BY id").fetchall()
        return {"cases":[dict(row) for row in rows],"history":[dict(row) for row in history]}
    @app.post("/api/cases", status_code=201)
    def create_case(body: CaseInput):
        if body.event_id not in event_ids:
            raise HTTPException(400,"Select an existing generated event.")
        if not body.note.strip():
            raise HTTPException(422,"A demo note is required.")
        case_id = "CASE-DEMO-" + uuid4().hex[:8].upper()
        now = utc_now()
        with connect() as db:
            db.execute("INSERT INTO demo_case VALUES (?,?,?,?,?)",
                       (case_id,body.event_id,body.note.strip(),"IN_REVIEW",now))
            db.execute("INSERT INTO demo_history(case_id,kind,detail,at) VALUES (?,?,?,?)",
                       (case_id,"created","Synthetic analyst note created",now))
        return {"id":case_id,"state":"IN_REVIEW"}
    @app.post("/api/cases/{case_id}/demo-review")
    def review(case_id: str, body: ReviewInput):
        if not body.rationale.strip():
            raise HTTPException(422,"A demo rationale is required.")
        state = "APPROVED_DEMO" if body.decision == "approved" else "RETURNED_DEMO"
        with connect() as db:
            count = db.execute("UPDATE demo_case SET state=? WHERE id=? AND state='IN_REVIEW'",
                               (state,case_id)).rowcount
            if not count:
                raise HTTPException(409,"Case is absent or already reviewed.")
            db.execute("INSERT INTO demo_history(case_id,kind,detail,at) VALUES (?,?,?,?)",
                       (case_id,"demo_review",body.rationale.strip(),utc_now()))
        return {"id":case_id,"state":state,"note":"Illustrative review, not independent authorization."}
    app.mount("/",StaticFiles(directory=ROOT / "securecloud" / "static",html=True),name="portal")
    return app
