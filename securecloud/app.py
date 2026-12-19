"""Local-only synthetic portfolio application. No external integrations or administration."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4
from .drafts import regression_suite
from .governed_ai import governed_summary, governance_evaluation
from .cloud import load_cloud_fixture, summarize_cloud
from .cloud_connectors import load_connector_fixture, connector_report
from .identity import identity_report
from .finops import load_finops_report
from .data_governance import load_data_governance
from .itsm import load_itsm_report
from .executive_plan import load_executive_plan
from .architecture_map import conceptual_map
from .assessment import load_assessment_report
from .delivery_plan import load_delivery_report
from .business_value import load_business_value
from .service_performance import load_service_performance
from .technology_standards import load_technology_standards
from .grc import load_grc_report
from .continuity import load_continuity_fixture, continuity_report
from .architecture_governance import load_architecture_catalog, architecture_report
from scripts.rehearse_service_lifecycle import summarize as summarize_service_lifecycle

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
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

class DraftReviewInput(BaseModel):
    decision: Literal["accepted_demo", "returned_demo"]
    rationale: str = Field(min_length=1, max_length=500)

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
    events_by_id = {e["event_id"]: e for e in fixture["events"]}
    assets_by_id = {a["asset_id"]: a for a in fixture["assets"]}
    event_ids = set(events_by_id)
    workspace = json.loads((ROOT / "fixtures" / "workspace-demo.json").read_text(encoding="utf-8"))
    cloud_plan = load_cloud_fixture(ROOT / "fixtures" / "cloud-demo.json")
    connector_fixture = load_connector_fixture(ROOT / "fixtures" / "cloud-connector-demo.json")
    architecture_catalog = load_architecture_catalog(ROOT / "fixtures" / "architecture-governance.json")
    service_lifecycle = summarize_service_lifecycle(json.loads(
        (ROOT / "fixtures" / "service-lifecycle-demo.json").read_text(encoding="utf-8")))
    continuity = continuity_report(load_continuity_fixture(ROOT / "fixtures" / "continuity-demo.json"))
    grc = load_grc_report(ROOT)
    architecture_map = conceptual_map(architecture_catalog)
    assessment = load_assessment_report(ROOT / "docs" / "architecture" / "current-acceptance-register.json", architecture_catalog)
    executive = load_executive_plan(ROOT / "fixtures" / "executive-plan-demo.json", architecture_catalog)
    itsm = load_itsm_report(ROOT, continuity, architecture_catalog)
    data_governance = load_data_governance(ROOT, architecture_catalog, governance_evaluation(fixture))
    finops = load_finops_report(ROOT, cloud_plan)
    delivery_plan = load_delivery_report(ROOT / "docs" / "architecture" / "delivery-planning-scenario.json", assessment, finops)
    business_value = load_business_value(ROOT / "fixtures" / "business-value-demo.json", executive, assessment, grc)
    performance = load_service_performance(ROOT / "fixtures" / "service-performance-demo.json", itsm, continuity)
    standards = load_technology_standards(ROOT / "fixtures" / "technology-standards-demo.json", assessment, ROOT / "docs" / "architecture" / "technology-decisions.md")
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
        CREATE TABLE IF NOT EXISTS demo_draft(
            case_id TEXT NOT NULL, revision INTEGER NOT NULL, body TEXT NOT NULL,
            state TEXT NOT NULL, created_at TEXT NOT NULL,
            PRIMARY KEY(case_id, revision));
        CREATE TABLE IF NOT EXISTS demo_draft_decision(
            case_id TEXT NOT NULL, revision INTEGER NOT NULL, decision TEXT NOT NULL,
            rationale TEXT NOT NULL, at TEXT NOT NULL,
            PRIMARY KEY(case_id, revision));
        """)
    app = FastAPI(title="SecureCloud AI — Synthetic local demo", version="0.18.0")
    @app.get("/api/health")
    def health():
        return {"status":"available","environment":"synthetic-local","identity":"not implemented"}
    @app.get("/api/architecture-governance")
    def architecture_governance():
        return architecture_report(architecture_catalog)

    @app.get("/api/technology-standards")
    def technology_standards_view():
        return standards

    @app.get("/api/service-performance")
    def service_performance_view():
        return performance

    @app.get("/api/business-value")
    def business_value_view():
        return business_value

    @app.get("/api/delivery-plan")
    def delivery_plan_view():
        return delivery_plan

    @app.get("/api/architecture-assessment")
    def architecture_assessment():
        return assessment

    @app.get("/api/finops")
    def finops_view():
        return finops

    @app.get("/api/data-governance")
    def data_governance_view():
        return data_governance

    @app.get("/api/itsm")
    def itsm_view():
        return itsm

    @app.get("/api/executive-plan")
    def executive_plan_view():
        return executive

    @app.get("/api/architecture-map")
    def architecture_map_view():
        return architecture_map

    @app.get("/api/grc")
    def grc_view():
        """Read-only internal fictional GRC reference report."""
        return grc

    @app.get("/api/continuity")
    def continuity_view():
        return continuity

    @app.get("/api/service-lifecycle")
    def service_lifecycle_view():
        """Read-only fixed fictional lifecycle evidence report."""
        return service_lifecycle

    @app.get("/api/identity")
    def identity():
        """Read-only report of fixed policy rehearsals, not an authorization endpoint."""
        return identity_report()
    @app.get("/api/inventory")
    def inventory():
        return fixture
    @app.get("/api/workspace")
    def workspace_view():
        """Only the fixed synthetic scope; no external source or controls."""
        return workspace
    @app.get("/api/cloud-connectors")
    def cloud_connectors():
        return connector_report(connector_fixture, cloud_plan)

    @app.get("/api/cloud")
    def cloud():
        return {**cloud_plan, "summary": summarize_cloud(cloud_plan)}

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
                "cloud_planning": summarize_cloud(cloud_plan),
                "scope_note": "Generated inventory and local demo decisions; no assurance or monitoring claim."}
    @app.get("/api/drafts")
    def drafts():
        with connect() as db:
            rows = db.execute("SELECT * FROM demo_draft ORDER BY case_id, revision DESC").fetchall()
            decisions = db.execute("SELECT * FROM demo_draft_decision ORDER BY at DESC").fetchall()
        return {"classification": "synthetic",
                "drafts": [{**dict(r), "body": json.loads(r["body"])} for r in rows],
                "decisions": [dict(r) for r in decisions]}

    @app.post("/api/cases/{case_id}/drafts", status_code=201)
    def create_draft(case_id: str):
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            case = db.execute("SELECT event_id FROM demo_case WHERE id=?", (case_id,)).fetchone()
            if not case:
                raise HTTPException(404, "Demo case not found.")
            event = events_by_id.get(case["event_id"])
            asset = assets_by_id.get(event["asset_id"]) if event else None
            body = governed_summary(event, asset)
            revision = db.execute("SELECT COALESCE(MAX(revision),0)+1 FROM demo_draft WHERE case_id=?", (case_id,)).fetchone()[0]
            db.execute("UPDATE demo_draft SET state='SUPERSEDED' WHERE case_id=? AND state='PENDING_DEMO'", (case_id,))
            state = "PENDING_DEMO" if body["outcome"] == "draft" else "INSUFFICIENT_EVIDENCE"
            db.execute("INSERT INTO demo_draft VALUES (?,?,?,?,?)", (case_id,revision,json.dumps(body),state,utc_now()))
        return {"case_id":case_id,"revision":revision,"state":state,"body":body}

    @app.post("/api/cases/{case_id}/drafts/{revision}/review")
    def review_draft(case_id: str, revision: int, body: DraftReviewInput):
        if not body.rationale.strip():
            raise HTTPException(422,"Fictional rationale required.")
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            latest = db.execute("SELECT MAX(revision) FROM demo_draft WHERE case_id=?", (case_id,)).fetchone()[0]
            if latest != revision:
                raise HTTPException(409,"Only the latest pending demo draft can be reviewed.")
            new_state = "ACCEPTED_DEMO" if body.decision == "accepted_demo" else "RETURNED_DEMO"
            changed = db.execute("UPDATE demo_draft SET state=? WHERE case_id=? AND revision=? AND state='PENDING_DEMO'", (new_state,case_id,revision)).rowcount
            if not changed:
                raise HTTPException(409,"Draft is not pending review.")
            db.execute("INSERT INTO demo_draft_decision VALUES (?,?,?,?,?)", (case_id,revision,body.decision,body.rationale.strip(),utc_now()))
        return {"case_id":case_id,"revision":revision,"state":new_state,"scope":"Demo decision only; no independent identity or operational authorization."}

    @app.get("/api/ai-governance")
    def ai_governance():
        return governance_evaluation(fixture)

    @app.get("/api/evaluation")
    def evaluation():
        return regression_suite(fixture)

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
    # Explicit media types for the two bundled assets avoid platform MIME registry differences.
    @app.get("/images/datacenter.webp", include_in_schema=False)
    def datacenter_image():
        return FileResponse(ROOT / "securecloud/static/images/datacenter.webp", media_type="image/webp")

    @app.get("/images/operations-center.webp", include_in_schema=False)
    def operations_center_image():
        return FileResponse(ROOT / "securecloud/static/images/operations-center.webp", media_type="image/webp")

    app.mount("/",StaticFiles(directory=ROOT / "securecloud" / "static",html=True),name="portal")
    return app
