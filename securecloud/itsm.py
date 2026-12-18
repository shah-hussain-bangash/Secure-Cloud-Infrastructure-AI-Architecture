"""Fixed fictional service-management reporting, no operational incident or change actions."""
from collections import Counter
import json
from pathlib import Path
from .architecture_governance import architecture_report


def itsm_report(fixture, continuity, catalog):
    if set(fixture) != {"classification","dataset","as_of","services","reviews","changes"} or fixture["classification"] != "synthetic" or fixture["dataset"] != "campus-itsm-rehearsal-v1" or continuity["classification"] != "synthetic":
        raise ValueError("Expected fixed fictional service management records.")
    service_refs = {s["id"]:s for s in continuity["services"]}
    gates = {g["id"]:g["status"] for g in architecture_report(catalog)["gates"]}
    services = []
    plans = {}
    for row in fixture["services"]:
        sid = row["service_id"]
        if set(row) != {"service_id","example_ack_minutes","support_window"} or sid in plans or sid not in service_refs:
            raise ValueError("Invalid or duplicate service reference.")
        if type(row["example_ack_minutes"]) is not int or row["example_ack_minutes"] <= 0:
            raise ValueError("Positive integer illustrative acknowledgement target required.")
        plans[sid] = row["example_ack_minutes"]
        services.append({**row,"service":service_refs[sid]["service"],"owner":service_refs[sid]["owner"]})
    if set(plans) != set(service_refs):
        raise ValueError("All fictional service plans must be present.")
    reviews = []
    expected_ids = {f"ITSM-DEMO-{i:02d}" for i in range(1,7)}
    if {r["id"] for r in fixture["reviews"]} != expected_ids or len(fixture["reviews"]) != len(expected_ids):
        raise ValueError("Expected six distinct review examples.")
    for row in fixture["reviews"]:
        if set(row) != {"id","service_id","topic","kind","example_elapsed_minutes","state"} or row["service_id"] not in plans:
            raise ValueError("Invalid review reference.")
        elapsed = row["example_elapsed_minutes"]
        if elapsed is not None and (type(elapsed) is not int or elapsed < 0):
            raise ValueError("Nonnegative integer or missing example elapsed time required.")
        target = plans[row["service_id"]]
        outcome = "unknown" if elapsed is None else "within_example_target" if elapsed <= target else "above_example_target"
        reviews.append({**row,"example_target_minutes":target,"outcome":outcome,
                        "service":service_refs[row["service_id"]]["service"]})
    changes = []
    expected_changes = {f"CHANGE-DEMO-{i:02d}" for i in range(1,4)}
    if {r["id"] for r in fixture["changes"]} != expected_changes or len(fixture["changes"]) != len(expected_changes):
        raise ValueError("Expected three distinct change planning examples.")
    for row in fixture["changes"]:
        if set(row) != {"id","service_id","topic","gate_id","decision"} or row["service_id"] not in plans or row["gate_id"] not in gates or row["decision"] not in ("Proposed only","Awaiting owner review","Not approved"):
            raise ValueError("Invalid fictional change planning reference.")
        changes.append({**row,"gate_status":gates[row["gate_id"]],"approved":False,
                        "service":service_refs[row["service_id"]]["service"]})
    counts = Counter(row["outcome"] for row in reviews)
    return {"classification":"synthetic","dataset":fixture["dataset"],"as_of":fixture["as_of"],
            "scope":"Fixed fictional service records and acknowledgement examples only. No live ticketing, measured SLA, incident response, change authorization or production approval.",
            "production_approved":False,"summary":{"services":len(services),"review_examples":len(reviews),"change_examples":len(changes),
            "outcomes":{k:counts[k] for k in ("within_example_target","above_example_target","unknown")}},
            "services":services,"reviews":reviews,"changes":changes}


def load_itsm_report(root: Path, continuity, catalog):
    return itsm_report(json.loads((root/"fixtures"/"itsm-demo.json").read_text(encoding="utf-8")), continuity, catalog)
