"""Bounded generated governance rehearsal, never an enterprise pilot approval."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory, gettempdir
from time import perf_counter


class PilotError(RuntimeError):
    pass


def rehearse_pilot():
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    from fastapi.testclient import TestClient
    import jwt
    from .access import AccessSettings
    from .app import create_app
    started=perf_counter()
    checks={}
    def require(name, condition):
        checks[name]=bool(condition)
        if not condition:
            raise PilotError("Isolated rehearsal check failed: "+name.replace("_"," "))
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    settings=AccessSettings("bearer",public,"urn:securecloud:pilot-lab","pilot-lab-api","GENERATED-PILOT")
    def headers(subject,roles,workspace="GENERATED-PILOT",request_key=None):
        now=datetime.now(timezone.utc)
        value={"Authorization":"Bearer "+jwt.encode({"sub":subject,"roles":roles,"iss":settings.issuer,"aud":settings.audience,
            "iat":now,"exp":now+timedelta(minutes=5),"workspace_id":workspace},key,algorithm="RS256")}
        if request_key:value["Idempotency-Key"]=request_key
        return value
    analyst=headers("generated-author",["analyst"],request_key="generated-pilot-case")
    reviewer=headers("generated-reviewer",["reviewer"])
    viewer=headers("generated-viewer",["viewer"])
    admin=headers("generated-admin",["admin"])
    payload={"event_id":"EVT-DEMO-02","note":"GENERATED-PILOT-NOTE"}
    with TemporaryDirectory(prefix="securecloud-pilot-") as temp:
        directory=Path(temp).resolve()
        assert directory.parent==Path(gettempdir()).resolve() and directory.name.startswith("securecloud-pilot-")
        database=directory/"pilot.sqlite"
        try:
            with TestClient(create_app(database,access_settings=settings,allow_external_connections=False)) as client:
                require("unauthenticated_read_denied",client.get("/api/cases").status_code==401)
                created=client.post("/api/cases",headers=analyst,json=payload)
                require("analyst_case_created",created.status_code==201)
                case=created.json()["id"]
                replay=client.post("/api/cases",headers=analyst,json=payload)
                require("same_request_recovers_original_case",replay.status_code==200 and replay.json()==created.json())
                require("different_payload_conflicts",client.post("/api/cases",headers=analyst,json={**payload,"note":"Different generated intent"}).status_code==409)
                require("other_workspace_denied",client.get("/api/cases",headers=headers("generated-author",["analyst"],workspace="OTHER-PILOT")).status_code==401)
                require("viewer_write_denied",client.post("/api/cases",headers=viewer,json=payload).status_code==403)
                draft=client.post(f"/api/cases/{case}/drafts",headers=analyst)
                require("authored_draft_created",draft.status_code==201)
                review_body={"decision":"accepted_demo","rationale":"Generated rehearsal evidence"}
                own=client.post(f"/api/cases/{case}/drafts/1/review",headers=headers("generated-author",["analyst","reviewer"]),json=review_body)
                require("self_review_denied",own.status_code==403)
                require("different_subject_draft_review",client.post(f"/api/cases/{case}/drafts/1/review",headers=reviewer,json=review_body).status_code==200)
                require("different_subject_case_review",client.post(f"/api/cases/{case}/demo-review",headers=reviewer,json={"decision":"approved","rationale":"Generated rehearsal evidence"}).status_code==200)
                audit=client.get("/api/workflow-audit",headers=viewer).json()
                require("four_attributed_workflow_records",len(audit["records"])==4 and all(r["actor_recorded"] for r in audit["records"]))
                require("stored_review_subjects_separate",all(r["separate_review"] is True for r in audit["records"] if r["kind"].endswith("reviewed")))
                require("audit_omits_generated_private_text","GENERATED-PILOT-NOTE" not in str(audit) and "generated-author" not in str(audit))
                require("viewer_recovery_denied",client.post("/api/recovery/rehearse",headers=viewer).status_code==403)
                recovered=client.post("/api/recovery/rehearse",headers=admin)
                require("disposable_recovery_passed",recovered.status_code==200 and recovered.json()["passed"] and not recovered.json()["active_workspace_modified"])
                tables=recovered.json()["tables"]
                require("case_receipt_preserved",any(r["table"]=="demo_case_request" and r["rows"]==1 and r["matched"] for r in tables))
                runtime=client.get("/api/implementation-status",headers=viewer).json()
                require("providers_remain_disconnected",runtime["database"]=="sqlite" and not runtime["cloud_connected"] and not runtime["model_connected"])
            with TestClient(create_app(database,access_settings=settings,allow_external_connections=False)) as restarted:
                again=restarted.post("/api/cases",headers=analyst,json=payload)
                current=restarted.get("/api/cases",headers=viewer).json()
                require("restart_keeps_receipt_and_final_state",again.status_code==200 and again.json()==created.json() and len(current["cases"])==1 and current["cases"][0]["state"]=="APPROVED_DEMO")
            with closing(sqlite3.connect(database)) as connection:
                receipt_count=connection.execute("SELECT COUNT(*) FROM demo_case_request").fetchone()[0]
            require("one_receipt_committed",receipt_count==1)
        except PilotError:
            raise
        except Exception:
            raise PilotError("The isolated rehearsal stopped before verification completed") from None
    return {"classification":"generated_local_pilot_rehearsal","recorded_at":datetime.now(timezone.utc).isoformat(),
            "elapsed_ms":round((perf_counter()-started)*1000,3),"checks":checks,"passed_local_rehearsal":all(checks.values()),
            "aggregate":{"cases":1,"drafts":1,"reviews":2,"receipts":receipt_count,"tables_compared":len(tables)},
            "active_workspace_modified":False,"temporary_workspace_retained":False,"external_provider_connections":0,
            "human_participants":0,"human_identity_established":False,"independent_approval":False,"enterprise_release_approved":False,
            "scope":"Generated records and locally issued test identities only. Distinct stored subjects are not proof of independent humans. This verifies a bounded local workflow, not an enterprise pilot, external integration, accessibility acceptance or production release."}
