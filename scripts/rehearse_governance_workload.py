"""Bounded synthetic governance workflow rehearsal using a disposable local database.

No network, user database, cloud accounts, devices, facilities systems, or actual
approvals. Timings cover sequential in-process requests, not human effort.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from securecloud.app import create_app
from scripts.verify_release import get_payload, post_payload, require

CASE_COUNT = 30


def run():
    checks = {}
    elapsed = []
    planned_cases = {}
    planned_drafts = {}
    event_counts = Counter()
    notes = []
    draft_rationales = []
    case_rationales = []
    superseded = 0
    with TemporaryDirectory(prefix="securecloud-governance-rehearsal-") as tmp:
        db_path = Path(tmp) / "workload.sqlite"
        with TestClient(create_app(db_path)) as client:
            inventory = get_payload(client, "/api/inventory")
            events = inventory["events"]
            require(len(events) == 3, "three generated event references")
            for i in range(CASE_COUNT):
                event_id = events[i % len(events)]["event_id"]
                note = f"Fictional workload note {i:02d}"
                notes.append(note)
                start = perf_counter()
                case = post_payload(client, "/api/cases", {"event_id": event_id, "note": note}, 201)
                cid = case["id"]
                event_counts[event_id] += 1
                draft = post_payload(client, f"/api/cases/{cid}/drafts", {}, 201)
                require(draft["body"]["evidence_refs"] == [event_id], "draft references selected generated event")
                if i % 5 == 0:
                    draft = post_payload(client, f"/api/cases/{cid}/drafts", {}, 201)
                    require(draft["revision"] == 2, "second illustrative draft revision")
                    superseded += 1
                revision = draft["revision"]
                draft_choice = (i // 3 + i % 3) % 3
                draft_state = "PENDING_DEMO"
                if draft_choice != 2:
                    decision = ("accepted_demo", "returned_demo")[draft_choice]
                    rationale = f"Fictional draft rationale {i:02d}"
                    draft_rationales.append(rationale)
                    reviewed = post_payload(client, f"/api/cases/{cid}/drafts/{revision}/review",
                                            {"decision": decision, "rationale": rationale}, 200)
                    draft_state = ("ACCEPTED_DEMO", "RETURNED_DEMO")[draft_choice]
                    require(reviewed["state"] == draft_state, "illustrative draft review result")
                planned_drafts[cid] = (revision, draft_state)
                records = get_payload(client, "/api/cases")
                current = next(x for x in records["cases"] if x["id"] == cid)
                require(current["state"] == "IN_REVIEW", "draft decision does not approve case")
                case_choice = (i // 3) % 3
                case_state = "IN_REVIEW"
                if case_choice != 2:
                    rationale = f"Fictional case rationale {i:02d}"
                    case_rationales.append(rationale)
                    review = post_payload(client, f"/api/cases/{cid}/demo-review",
                                          {"decision": ("approved", "returned")[case_choice],
                                           "rationale": rationale}, 200)
                    case_state = ("APPROVED_DEMO", "RETURNED_DEMO")[case_choice]
                    require(review["state"] == case_state, "illustrative case review result")
                planned_cases[cid] = (event_id, case_state)
                elapsed.append((perf_counter() - start) * 1000)
            cases = get_payload(client, "/api/cases")
            drafts = get_payload(client, "/api/drafts")
            report = get_payload(client, "/api/report")
            check_cases = {c["id"]: (c["event_id"], c["state"]) for c in cases["cases"]}
            actual_latest = {}
            for draft in drafts["drafts"]:
                old = actual_latest.get(draft["case_id"])
                if old is None or draft["revision"] > old["revision"]:
                    actual_latest[draft["case_id"]] = draft
            actual_draft_states = Counter(d["state"] for d in actual_latest.values())
            expected_counts = dict(Counter(state for _, state in planned_cases.values()))
            checks["all_cases_match_plan"] = len(cases["cases"]) == CASE_COUNT and check_cases == planned_cases
            checks["generated_source_distribution"] = len(event_counts) == 3 and all(v == 10 for v in event_counts.values())
            checks["all_latest_drafts_match_plan"] = {k: (d["revision"], d["state"]) for k, d in actual_latest.items()} == planned_drafts
            checks["superseded_revisions_retained"] = len(drafts["drafts"]) == CASE_COUNT + superseded and sum(d["state"] == "SUPERSEDED" for d in drafts["drafts"]) == superseded
            checks["draft_decision_counts"] = len(drafts["decisions"]) == len(draft_rationales)
            checks["separate_case_decision_counts"] = report["case_counts"] == expected_counts and len(cases["history"]) == CASE_COUNT + len(case_rationales)
            checks["aggregate_report_omits_free_text"] = all(v not in json.dumps(report) for v in notes + draft_rationales + case_rationales)
            checks["scope_labels_preserved"] = report["classification"] == "synthetic" and not get_payload(client, "/api/architecture-governance")["production_ready"]
            baseline = (cases, drafts, report)
        with TestClient(create_app(db_path)) as reopened:
            checks["disposable_reopen_preserves_workload"] = baseline == tuple(get_payload(reopened, p) for p in ("/api/cases", "/api/drafts", "/api/report"))
    require(all(checks.values()), "bounded governance workload contract")
    return {
        "classification": "synthetic",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "platform": platform.system(),
        "cases": CASE_COUNT, "generated_event_references": len(event_counts),
        "cases_per_event": sorted(event_counts.values()), "case_counts": expected_counts,
        "latest_draft_counts": dict(actual_draft_states), "draft_revisions": CASE_COUNT + superseded,
        "superseded_revisions": superseded, "draft_decisions": len(draft_rationales),
        "case_decisions": len(case_rationales), "history_records": len(cases["history"]),
        "performance": {"method": "Sequential wall-clock per generated case, including local requests and response parsing; variable illustrative decision count.",
                        "median_ms": round(median(elapsed), 3),
                        "p95_ms": round(sorted(elapsed)[(95 * len(elapsed) + 99) // 100 - 1], 3)},
        "checks": checks, "passed": sum(checks.values()), "total": len(checks),
        "production_ready": False, "actual_business_outcomes_measured": False,
        "scope": "Generated workload, temporary SQLite database and in-process TestClient only. Not throughput, human handling time, production security, model accuracy or actual business-impact evidence.",
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
