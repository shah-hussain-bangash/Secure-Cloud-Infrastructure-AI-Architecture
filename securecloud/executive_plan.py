"""Fixed illustrative executive decision and planning report; no investment authorization."""
import json
from pathlib import Path
from .architecture_governance import architecture_report


def executive_plan(fixture, catalog):
    if set(fixture) != {"classification","dataset","as_of","currency","illustrative_envelope","workstreams","scenarios"} or fixture["classification"] != "synthetic" or fixture["dataset"] != "campus-executive-planning-v1" or fixture["currency"] != "AED":
        raise ValueError("Expected fixed fictional planning fixture.")
    envelope = fixture["illustrative_envelope"]
    if type(envelope) is not int or envelope <= 0:
        raise ValueError("Positive integer illustrative envelope required.")
    architecture = architecture_report(catalog)
    requirements = {r["id"]:r for r in architecture["requirements"]}
    gates = {g["id"]:g for g in architecture["gates"]}
    raw = fixture["workstreams"]
    ids = {r["id"] for r in raw}
    if ids != {f"PLAN-DEMO-{i:02d}" for i in range(1,6)} or len(raw) != len(ids):
        raise ValueError("Expected five distinct fictional workstreams.")
    rows = []
    cost = {}
    for item in raw:
        if set(item) != {"id","title","owner","window","cost_aed","requirement_ids","gate_ids","decision"}:
            raise ValueError("Unexpected workstream fields.")
        value = item["cost_aed"]
        if type(value) is not int or value <= 0 or item["window"] not in ("Foundation","Evaluation","Acceptance review"):
            raise ValueError("Invalid planning amount or window.")
        for field, refs in (("requirement_ids", requirements), ("gate_ids", gates)):
            values = item[field]
            if not values or len(set(values)) != len(values) or not set(values) <= refs.keys():
                raise ValueError("Invalid planning reference.")
        cost[item["id"]] = value
        rows.append({**item, "decision_state":"proposed_only",
                     "requirement_evidence":[{"id":i,"status":requirements[i]["status"]} for i in item["requirement_ids"]],
                     "gate_evidence":[{"id":i,"status":gates[i]["status"]} for i in item["gate_ids"]]})
    scenarios = []
    raw_scenarios = fixture["scenarios"]
    expected = {f"SCENARIO-DEMO-{i:02d}" for i in range(1,4)}
    if {r["id"] for r in raw_scenarios} != expected or len(raw_scenarios) != len(expected):
        raise ValueError("Expected three distinct fictional scenarios.")
    for scenario in raw_scenarios:
        if set(scenario) != {"id","name","workstream_ids"}:
            raise ValueError("Unexpected scenario fields.")
        refs = scenario["workstream_ids"]
        if not refs or len(set(refs)) != len(refs) or not set(refs) <= ids:
            raise ValueError("Invalid scenario workstream reference.")
        total = sum(cost[r] for r in refs)
        scenarios.append({**scenario, "illustrative_cost_aed":total,"envelope_difference_aed":envelope-total,
                          "arithmetic_status":"within_example_envelope" if total <= envelope else "above_example_envelope",
                          "approved":False})
    return {
        "classification":"synthetic","dataset":fixture["dataset"],"as_of":fixture["as_of"],
        "scope":"Arbitrary planning inputs only; not vendor quotes, investment advice, budget authorization, benefit estimates or production readiness.",
        "currency":"AED","illustrative_envelope":envelope,"production_approved":False,
        "summary":{"workstreams":len(rows),"scenarios":len(scenarios),"proposed_decisions":len(rows),"all_workstreams_cost_aed":sum(cost.values())},
        "workstreams":rows,"scenarios":scenarios,
    }


def load_executive_plan(path: Path, catalog):
    return executive_plan(json.loads(path.read_text(encoding="utf-8")), catalog)
