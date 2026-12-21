"""R01-R10 evidence-aware local delivery status; never grants release authority."""
from copy import deepcopy
import json
from pathlib import Path
import re
from .implementation import environment_status
from .review_package import describe_package, PackageError

REFERENCE_PROOF="evidence/release-workbench-local-acceptance.json"
POSTGRES_PROOF="evidence/postgres-lab-acceptance.json"
REFERENCE_CRITERIA={"test_suite","integrated_checks","fixed_scenarios","api_measurement_coverage","disposable_recovery","synthetic_scope"}
POSTGRES_CRITERIA={"bound_workspace_enforced","case_retry_parity","audit_parity","sqlite_migration_parity","dump_restore_parity","separate_review_enforced"}


def load_catalog(root):
    path=Path(root)/"fixtures/enterprise-delivery-plan.json"
    if path.stat().st_size>65536:raise ValueError("Delivery catalog is oversized")
    data=json.loads(path.read_text(encoding="utf-8"))
    phases=data["phases"]
    if data.get("format_version")!=1 or len(phases)!=10 or {p["id"] for p in phases}!={f"R{i:02}" for i in range(1,11)}:
        raise ValueError("Delivery catalog must contain R01-R10 exactly once")
    for phase in phases:
        for key in ("title","owner","local_capability","next_action","acceptance_needed"):
            if not isinstance(phase[key],str) or not phase[key].strip():raise ValueError("Delivery catalog field missing")
        if phase["gate_kind"] not in {"reference","postgres","human","integration","external","pilot"}:raise ValueError("Unknown gate kind")
        for value in phase["evidence"]:
            if not isinstance(value,str) or not re.fullmatch(r"(?:docs|evidence)/[A-Za-z0-9_./-]+",value) or ".." in value.split("/"):
                raise ValueError("Unsupported evidence reference")
    return phases


def _read_proof(root,name,source_id):
    try:
        path=Path(root)/name
        if path.stat().st_size>131072:return None
        value=json.loads(path.read_text(encoding="utf-8"))
        return value if source_id and value.get("format_version")==1 and value.get("source_id")==source_id else None
    except (OSError,ValueError,TypeError,AttributeError):
        return None


def reference_verified(proof):
    if not isinstance(proof,dict) or proof.get("classification")!="local_reference_acceptance":return False
    result=proof.get("quality",{})
    if not isinstance(result,dict):return False
    tests=result.get("tests",{});decision=result.get("decision",{});environment=result.get("environment",{})
    if not all(isinstance(value,dict) for value in (tests,decision,environment)):return False
    criteria=decision.get("criteria",{});browser=proof.get("browser",{})
    if not isinstance(criteria,dict) or not isinstance(browser,dict):return False
    run=tests.get("run")
    return (environment.get("reference_environment_matches") is True
            and type(run) is int and run>0 and tests.get("successful") is True
            and all(type(tests.get(name)) is int and tests[name]==0 for name in ("failures","errors","skipped","expected_failures","unexpected_successes"))
            and set(criteria)==REFERENCE_CRITERIA and all(v is True for v in criteria.values())
            and decision.get("local_reference_accepted") is True and decision.get("production_ready") is False
            and set(browser)=={"fixture","bearer"}
            and all(isinstance(v,dict) and v.get("passed") is True and type(v.get("checks")) is int and v["checks"]>0 for v in browser.values()))


def postgres_verified(proof):
    if not isinstance(proof,dict) or proof.get("classification")!="isolated_postgresql_acceptance":return False
    checks=proof.get("checks",{})
    return (isinstance(checks,dict) and proof.get("passed") is True and POSTGRES_CRITERIA<=set(checks)
            and all(v is True for v in checks.values()) and proof.get("production_ready") is False)


def delivery_report(root,mode,database,workspace_bound=False,last_pilot=None,can_rehearse=False,pilot_running=False):
    phases=deepcopy(load_catalog(root))
    try:
        package=describe_package(Path(root))
        source_id=package.get("content_id") if package.get("available") else None
    except (PackageError,OSError):
        source_id=None
    environment=environment_status()
    reference=_read_proof(root,REFERENCE_PROOF,source_id)
    postgres=_read_proof(root,POSTGRES_PROOF,source_id)
    ref_ok=reference_verified(reference) and environment.get("reference_environment_matches") is True
    pg_ok=postgres_verified(postgres)
    pilot_ok=bool(last_pilot and last_pilot.get("passed_local_rehearsal") is True)
    for phase in phases:
        key=phase["gate_kind"]
        phase["enterprise_release_authority"]=False
        phase["local_gate_verified"]=(phase["id"]=="R01" and ref_ok) or (phase["id"]=="R04" and pg_ok)
        if phase["local_gate_verified"]:
            phase["status"]="Local gate verified"
            phase["acceptance_needed"]="Local evidence requirement met for this selected source. Production ownership and release approval remain separate."
            phase["next_action"]="Review the recorded evidence; repeat verification after selected-source changes."
        elif key=="reference":
            phase["status"]="Reference verification required"
        elif key=="postgres":
            phase["status"]="Engine evidence required"
        elif key=="human":
            phase["status"]="Human acceptance required"
        elif key=="integration":
            phase["status"]="Integration disconnected"
        elif key=="external":
            phase["status"]="External execution pending"
        else:
            phase["status"]="Local rehearsal passed; enterprise decision pending" if pilot_ok else "Local rehearsal available; enterprise decision pending"
        if phase["id"]=="R01" and ref_ok:
            phase["evidence"]=[REFERENCE_PROOF,*phase["evidence"]]
        if phase["id"]=="R04" and pg_ok:
            phase["evidence"]=[POSTGRES_PROOF,*phase["evidence"]]
    return {"classification":"local_engineering_handoff","scope":"Local engineering and recorded evidence only. Human/provider gates remain open until independently evidenced; this report cannot approve release.",
            "phases":phases,"source_id":source_id,"environment":environment,
            "runtime":{"access_mode":mode,"database":database,"workspace_binding_enforced":workspace_bound,
                       "provider_connections":"disconnected","spending_policy":"zero; billing settings are not queried"},
            "summary":{"work_packages":10,"local_gates_verified":sum(p["local_gate_verified"] for p in phases),
                       "other_gates_pending":sum(not p["local_gate_verified"] for p in phases)},
            "pilot":{"can_rehearse":can_rehearse,"running":pilot_running,"last_rehearsal":last_pilot},
            "independent_approval":False,"enterprise_release_approved":False,"production_ready":False,
            "evidence_scope":"Recorded proof must match the selected source ID. Local files and checksums are not independent signatures or human acceptance."}
