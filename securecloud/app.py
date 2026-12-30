"""Local-only synthetic portfolio application. No external integrations or administration."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import io
import os
from threading import Lock
from time import perf_counter
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4
from .drafts import regression_suite
from .governed_ai import governed_summary, governance_evaluation
from .offline_ai import benchmark_report, generated_example, evaluate_upload, EvaluationError, StaleBenchmark, MAX_BYTES
from .cloud import load_cloud_fixture, summarize_cloud
from .cloud_connectors import load_connector_fixture, connector_report
from .cloud_snapshots import catalog as snapshot_catalog, generated_example as snapshot_example, compare_upload, SnapshotError, StaleCatalog, MAX_BYTES as SNAPSHOT_MAX_BYTES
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

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.exceptions import RequestValidationError
from .access import AccessSettings, authorize, verify_access, independent_reviewer
from .persistence import Database
from .implementation import implementation_report
from .operations import OperationMetrics, readiness_report
from .request_observation import request_logging_enabled, emit_request_event
from .recovery import rehearse_recovery, RecoveryError
from .review_package import describe_package, build_package, PackageError, SnapshotChanged
from .workflow_audit import workflow_audit
from .enterprise_delivery import delivery_report
from .pilot_rehearsal import rehearse_pilot, PilotError
from .case_retry import InvalidRequestKey, RequestConflict, validated_key, request_scope, replay_case
from scripts.analyze_evaluation import read_observations, summarize as summarize_observations, ObservationError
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

class ObservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv_text: str = Field(max_length=65536)
    planned_participants: int = Field(default=3, ge=1, le=1000, strict=True)

class ReviewPackageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_content_id: str = Field(pattern=r"^[0-9a-f]{64}$")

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

def create_app(db_path: Path | None = None, *, access_settings=None, database_url=None, allow_external_connections=None):
    """Create the synthetic workspace; integrations stay disconnected by default."""
    log_api_requests = request_logging_enabled()
    access = access_settings or AccessSettings.from_environment()
    selected_url = database_url if database_url is not None else (None if db_path is not None else os.environ.get("SECURECLOUD_DATABASE_URL"))
    if allow_external_connections is not None and type(allow_external_connections) is not bool:
        raise ValueError("Connection opt-in must be a boolean")
    allow_external = (os.environ.get("SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS") == "true") if allow_external_connections is None else allow_external_connections
    db_path = Path(db_path or ROOT / ".local" / "demo.sqlite3")
    database = Database(db_path, selected_url, allow_external)
    workspace_bound = database.enforce_workspace(access.workspace_id)
    recovery_lock = Lock()
    latest_recovery = None
    pilot_lock = Lock()
    latest_pilot = None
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
    connect = database.connect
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
        CREATE TABLE IF NOT EXISTS demo_case_request(
            actor_scope TEXT NOT NULL, request_key TEXT NOT NULL,
            case_id TEXT NOT NULL REFERENCES demo_case(id) ON DELETE CASCADE,
            PRIMARY KEY(actor_scope,request_key));
        CREATE TABLE IF NOT EXISTS demo_case_actor(
            case_id TEXT PRIMARY KEY REFERENCES demo_case(id), subject TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS demo_draft_actor(
            case_id TEXT NOT NULL, revision INTEGER NOT NULL, subject TEXT NOT NULL,
            PRIMARY KEY(case_id, revision),
            FOREIGN KEY(case_id, revision) REFERENCES demo_draft(case_id, revision));
        CREATE TABLE IF NOT EXISTS demo_review_actor(
            case_id TEXT NOT NULL, kind TEXT NOT NULL, revision INTEGER NOT NULL,
            subject TEXT NOT NULL, at TEXT NOT NULL,
            PRIMARY KEY(case_id, kind, revision));
        """)
    operation_metrics=OperationMetrics()
    app = FastAPI(title="SecureCloud AI — Synthetic local demo", version="0.21.0")

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error):
        if request.url.path == "/api/workflow-audit":
            return JSONResponse({"detail": "Use a generated CASE-DEMO identifier, supported action type, limit 1-100 and offset 0-10000"}, status_code=422)
        if request.url.path == "/api/evaluation-analysis":
            return JSONResponse({"detail": "Invalid analysis input; use the nine-column template, at most 65536 characters and 1–1000 planned participants"}, status_code=422)
        from fastapi.exception_handlers import request_validation_exception_handler
        return await request_validation_exception_handler(request, error)

    @app.middleware("http")
    async def access_boundary(request: Request, call_next):
        request.state.principal = None
        if access.mode == "bearer" and request.url.path.startswith("/api/") and request.url.path not in {"/api/health", "/api/auth/config"}:
            try:
                principal = verify_access(request.headers.get("authorization", ""), access)
                authorize(principal, request.method, request.url.path)
                request.state.principal = principal
            except HTTPException as error:
                return JSONResponse({"detail": error.detail}, status_code=error.status_code, headers={**(error.headers or {}), "Cache-Control": "no-store"})
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Exception)
    async def unhandled_api_error(request: Request, error):
        # ServerErrorMiddleware still propagates the error to the server; this
        # response exposes only our server-generated correlation identifier.
        if not request.url.path.startswith("/api/"):
            return Response("Internal Server Error", status_code=500, media_type="text/plain")
        identifier = getattr(request.state, "request_id", None)
        headers = {"Cache-Control": "no-store"}
        if identifier:
            headers["X-Request-ID"] = identifier
        return JSONResponse({"detail": "Internal server error"}, status_code=500, headers=headers)

    @app.middleware("http")
    async def observe_api_headers(request: Request, call_next):
        is_api = request.url.path.startswith("/api/")
        identifier = uuid4().hex if is_api else None
        if is_api:
            request.state.request_id = identifier
        started = perf_counter(); status = 500; response_headers = False
        try:
            response = await call_next(request); status = response.status_code; response_headers = True
            if is_api:
                response.headers["X-Request-ID"] = identifier
            return response
        finally:
            if is_api:
                route = getattr(request.scope.get("route"), "path", None)
                duration = (perf_counter()-started)*1000
                if request.url.path != "/api/operations/metrics":
                    operation_metrics.record(route, request.method, status, duration)
                emit_request_event(enabled=log_api_requests, request_id=identifier,
                    route=route, declared_routes=declared_api_routes, method=request.method,
                    status=status, duration_ms=duration, response_headers=response_headers)

    @app.get("/api/operations/readiness")
    def operations_readiness(request: Request):
        principal=request.state.principal
        allowed=principal is None or "admin" in principal.roles
        report=readiness_report(database,can_read_metrics=allowed)
        return JSONResponse(report,status_code=200 if report["ready_for_local_reference"] else 503)

    @app.get("/api/operations/metrics")
    def operations_metrics():
        return operation_metrics.snapshot()

    @app.get("/api/auth/config")
    def auth_config():
        return {"mode": access.mode, "external_signin": False,
                "workspace_binding_enforced": workspace_bound,
                "note": "Local bearer verification only; no identity provider session" if access.mode == "bearer" else "Unauthenticated synthetic fixture mode"}

    @app.get("/api/auth/me")
    def auth_me(request: Request):
        principal = request.state.principal
        return {"mode": access.mode, "roles": sorted(principal.roles) if principal else [],
                "authenticated": principal is not None}

    @app.get("/api/implementation-status")
    def implementation_status():
        return implementation_report(access.mode, database.kind, allow_external, workspace_bound=workspace_bound)

    @app.get("/api/workflow-audit")
    def workflow_audit_report(kind: Literal["case_created", "draft_created", "draft_reviewed", "case_reviewed"] | None = None,
                              case_id: str | None = Query(default=None, min_length=18, max_length=18, pattern=r"^CASE-DEMO-[0-9A-Fa-f]{8}$"),
                              limit: int = Query(default=25, ge=1, le=100),
                              offset: int = Query(default=0, ge=0, le=10000)):
        try:
            return workflow_audit(database, kind=kind, case_id=case_id.upper() if case_id else None, limit=limit, offset=offset)
        except NotImplementedError as error:
            raise HTTPException(501, str(error)) from None

    @app.get("/api/cloud-snapshots/catalog")
    def cloud_snapshot_catalog(request: Request):
        principal=request.state.principal
        return {**snapshot_catalog(cloud_plan,connector_fixture),"can_compare":principal is None or bool(principal.roles & {"analyst","admin"})}

    @app.get("/api/cloud-snapshots/example")
    def cloud_snapshot_example():
        return snapshot_example(cloud_plan,connector_fixture)

    @app.post("/api/cloud-snapshots/compare")
    async def cloud_snapshot_compare(request: Request):
        if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":
            raise HTTPException(415,"Use application/json for an offline snapshot")
        content=bytearray()
        async for chunk in request.stream():
            if len(content)+len(chunk)>SNAPSHOT_MAX_BYTES:
                raise HTTPException(413,"Cloud snapshot input is limited to 128 KiB")
            content.extend(chunk)
        try:
            return compare_upload(bytes(content),cloud_plan,connector_fixture)
        except StaleCatalog as error:
            raise HTTPException(409,str(error)) from None
        except SnapshotError:
            raise HTTPException(422,"Invalid cloud snapshot JSON; use the current generated example and fictional provider fields") from None

    @app.get("/api/offline-ai/benchmark")
    def offline_ai_benchmark(request: Request):
        principal=request.state.principal
        return {**benchmark_report(fixture),"can_evaluate":principal is None or bool(principal.roles & {"analyst","admin"})}

    @app.get("/api/offline-ai/example")
    def offline_ai_example():
        return generated_example(fixture)

    @app.post("/api/offline-ai/evaluate")
    async def offline_ai_evaluate(request: Request):
        if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":
            raise HTTPException(415,"Use an application/json offline evaluation file")
        content=bytearray()
        async for chunk in request.stream():
            if len(content)+len(chunk)>MAX_BYTES:
                raise HTTPException(413,"Offline evaluation is limited to 128 KiB")
            content.extend(chunk)
        try:
            return evaluate_upload(bytes(content),fixture)
        except StaleBenchmark as error:
            raise HTTPException(409,str(error)) from None
        except EvaluationError:
            raise HTTPException(422,"Invalid offline evaluation JSON; use the current generated example and bounded telemetry fields") from None

    @app.get("/api/development-status")
    def development_status(request: Request):
        principal = request.state.principal
        allowed = principal is None or "admin" in principal.roles
        try:
            return delivery_report(ROOT, access.mode, database.kind, workspace_bound, latest_pilot, allowed, pilot_running=pilot_lock.locked())
        except (OSError, ValueError, KeyError, TypeError):
            raise HTTPException(503, "Development acceptance status is unavailable; inspect local source configuration") from None

    @app.post("/api/pilot/rehearse")
    def pilot_rehearsal():
        nonlocal latest_pilot
        if not pilot_lock.acquire(blocking=False):
            raise HTTPException(409, "An isolated local pilot is already running")
        latest_pilot = None
        try:
            latest_pilot = rehearse_pilot()
            return latest_pilot
        except PilotError as error:
            raise HTTPException(422, str(error)) from None
        finally:
            pilot_lock.release()

    @app.get("/api/recovery/status")
    def recovery_status(request: Request):
        principal = request.state.principal
        return {"engine": database.kind, "available": database.kind == "sqlite",
                "can_rehearse": principal is None or "admin" in principal.roles,
                "last_rehearsal": latest_recovery,
                "note": "Temporary copies only. The active workspace is opened read-only; no active restore or downloadable backup."}

    @app.get("/api/review-package/status")
    def review_package_status(request: Request):
        principal = request.state.principal
        allowed = principal is None or bool(principal.roles & {"reviewer", "admin"})
        try:
            return {**describe_package(ROOT), "can_download": allowed}
        except PackageError as error:
            return {"available": False, "can_download": False, "independent_review": "not_assessed", "note": str(error)}

    @app.post("/api/review-package")
    def review_package_download(body: ReviewPackageInput):
        try:
            package = build_package(ROOT, body.expected_content_id)
        except SnapshotChanged as error:
            raise HTTPException(409, str(error)) from None
        except PackageError as error:
            raise HTTPException(422, str(error)) from None
        return Response(package.data, media_type="application/zip", headers={
            "Content-Disposition": f'attachment; filename="securecloud-review-{package.content_id[:12]}.zip"',
            "X-Review-Content-ID": package.content_id})

    @app.post("/api/recovery/rehearse")
    def recovery_rehearsal():
        nonlocal latest_recovery
        if database.kind != "sqlite":
            raise HTTPException(501, "PostgreSQL recovery is not implemented or validated")
        if not recovery_lock.acquire(blocking=False):
            raise HTTPException(409, "A local recovery rehearsal is already running")
        try:
            latest_recovery = rehearse_recovery(database.path)
            return latest_recovery
        except RecoveryError as error:
            raise HTTPException(422, str(error)) from None
        finally:
            recovery_lock.release()

    @app.post("/api/evaluation-analysis")
    def evaluation_analysis(body: ObservationInput):
        try:
            pairs = read_observations(io.StringIO(body.csv_text))
            return summarize_observations(pairs, body.planned_participants)
        except ObservationError as error:
            raise HTTPException(422, str(error)) from None
    @app.get("/api/health")
    def health():
        return {"status":"available","environment":"synthetic-local","identity":"not implemented" if access.mode == "demo" else "local bearer enforced"}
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
    def create_draft(case_id: str, request: Request):
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            case = db.execute("SELECT event_id FROM demo_case WHERE id=?", (case_id,)).fetchone()
            if not case:
                raise HTTPException(404, "Demo case not found.")
            principal = request.state.principal
            if principal:
                owner = db.execute("SELECT subject FROM demo_case_actor WHERE case_id=?", (case_id,)).fetchone()
                if owner is None or owner["subject"] != principal.subject:
                    raise HTTPException(403, "Only the recorded case author can create its drafts")
            event = events_by_id.get(case["event_id"])
            asset = assets_by_id.get(event["asset_id"]) if event else None
            body = governed_summary(event, asset)
            revision = db.execute("SELECT COALESCE(MAX(revision),0)+1 FROM demo_draft WHERE case_id=?", (case_id,)).fetchone()[0]
            db.execute("UPDATE demo_draft SET state='SUPERSEDED' WHERE case_id=? AND state='PENDING_DEMO'", (case_id,))
            state = "PENDING_DEMO" if body["outcome"] == "draft" else "INSUFFICIENT_EVIDENCE"
            db.execute("INSERT INTO demo_draft VALUES (?,?,?,?,?)", (case_id,revision,json.dumps(body),state,utc_now()))
            if principal:
                db.execute("INSERT INTO demo_draft_actor VALUES (?,?,?)", (case_id,revision,principal.subject))
        return {"case_id":case_id,"revision":revision,"state":state,"body":body}

    @app.post("/api/cases/{case_id}/drafts/{revision}/review")
    def review_draft(case_id: str, revision: int, body: DraftReviewInput, request: Request):
        if not body.rationale.strip():
            raise HTTPException(422,"Fictional rationale required.")
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            latest = db.execute("SELECT MAX(revision) FROM demo_draft WHERE case_id=?", (case_id,)).fetchone()[0]
            if latest != revision:
                raise HTTPException(409,"Only the latest pending demo draft can be reviewed.")
            independent_reviewer(db, case_id, request.state.principal, revision)
            new_state = "ACCEPTED_DEMO" if body.decision == "accepted_demo" else "RETURNED_DEMO"
            changed = db.execute("UPDATE demo_draft SET state=? WHERE case_id=? AND revision=? AND state='PENDING_DEMO'", (new_state,case_id,revision)).rowcount
            if not changed:
                raise HTTPException(409,"Draft is not pending review.")
            db.execute("INSERT INTO demo_draft_decision VALUES (?,?,?,?,?)", (case_id,revision,body.decision,body.rationale.strip(),utc_now()))
            if request.state.principal:
                db.execute("INSERT INTO demo_review_actor VALUES (?,?,?,?,?)", (case_id,"draft",revision,request.state.principal.subject,utc_now()))
        return {"case_id":case_id,"revision":revision,"state":new_state,"scope":"Locally authenticated review; no operational authorization or enterprise acceptance." if request.state.principal else "Demo decision only; no independent identity or operational authorization."}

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
    def create_case(body: CaseInput, request: Request, response: Response):
        try:
            key = validated_key(request.headers.get("idempotency-key"))
        except InvalidRequestKey as error:
            raise HTTPException(422, str(error)) from None
        note = body.note.strip()
        if not note:
            raise HTTPException(422,"A demo note is required.")
        scope = request_scope(access, request.state.principal)
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if key is not None:
                try:
                    previous = replay_case(db, scope, key, body.event_id, note)
                except RequestConflict as error:
                    raise HTTPException(409, str(error)) from None
                if previous is not None:
                    response.status_code = 200
                    response.headers["Idempotency-Replayed"] = "true"
                    return {"id":previous,"state":"IN_REVIEW"}
            if body.event_id not in event_ids:
                raise HTTPException(400,"Select an existing generated event.")
            case_id = "CASE-DEMO-" + uuid4().hex[:8].upper()
            now = utc_now()
            db.execute("INSERT INTO demo_case VALUES (?,?,?,?,?)",
                       (case_id,body.event_id,note,"IN_REVIEW",now))
            if request.state.principal:
                db.execute("INSERT INTO demo_case_actor VALUES (?,?)", (case_id,request.state.principal.subject))
            db.execute("INSERT INTO demo_history(case_id,kind,detail,at) VALUES (?,?,?,?)",
                       (case_id,"created","Synthetic analyst note created",now))
            if key is not None:
                db.execute("INSERT INTO demo_case_request VALUES (?,?,?)", (scope,key,case_id))
                response.headers["Idempotency-Replayed"] = "false"
        return {"id":case_id,"state":"IN_REVIEW"}
    @app.post("/api/cases/{case_id}/demo-review")
    def review(case_id: str, body: ReviewInput, request: Request):
        if not body.rationale.strip():
            raise HTTPException(422,"A demo rationale is required.")
        state = "APPROVED_DEMO" if body.decision == "approved" else "RETURNED_DEMO"
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            independent_reviewer(db, case_id, request.state.principal)
            count = db.execute("UPDATE demo_case SET state=? WHERE id=? AND state='IN_REVIEW'",
                               (state,case_id)).rowcount
            if not count:
                raise HTTPException(409,"Case is absent or already reviewed.")
            db.execute("INSERT INTO demo_history(case_id,kind,detail,at) VALUES (?,?,?,?)",
                       (case_id,"demo_review",body.rationale.strip(),utc_now()))
            if request.state.principal:
                db.execute("INSERT INTO demo_review_actor VALUES (?,?,?,?,?)", (case_id,"case",0,request.state.principal.subject,utc_now()))
        return {"id":case_id,"state":state,"note":"Locally authenticated separate reviewer; no operational authority." if request.state.principal else "Illustrative review, not independent authorization."}
    # Explicit media types for the two bundled assets avoid platform MIME registry differences.
    @app.get("/images/datacenter.webp", include_in_schema=False)
    def datacenter_image():
        return FileResponse(ROOT / "securecloud/static/images/datacenter.webp", media_type="image/webp")

    @app.get("/images/operations-center.webp", include_in_schema=False)
    def operations_center_image():
        return FileResponse(ROOT / "securecloud/static/images/operations-center.webp", media_type="image/webp")

    app.mount("/",StaticFiles(directory=ROOT / "securecloud" / "static",html=True),name="portal")
    declared_api_routes = frozenset(route.path for route in app.routes if getattr(route,"path","").startswith("/api/"))
    operation_metrics.configure_routes(declared_api_routes)
    return app

