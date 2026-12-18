"""Offline cloud fixture contract; no SDK, network, credentials or discovery.

The input field names intentionally describe fictional local examples, not
vendor API schemas. Decisions concern fixture admission, not real cloud health.
"""
from datetime import datetime, timedelta
from typing import Literal
from pathlib import Path
import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError

PROVIDERS = ("Azure", "AWS", "GCP")
SCOPE = "CAMPUS-DEMO-A"
POLICY = "synthetic-connector-v1"
MAX_AGE = timedelta(hours=1)
FIELDS = {
    "Azure": ("demo_group", "demo_service", "demo_owner"),
    "AWS": ("demo_label", "demo_category", "demo_team"),
    "GCP": ("demo_item", "demo_type", "demo_custodian"),
}


class Batch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    provider: Literal["Azure", "AWS", "GCP"]
    classification: Literal["synthetic"]
    scope: Literal["CAMPUS-DEMO-A"]
    observed_at: str
    records: list[dict[str, str]] = Field(min_length=1, max_length=20)


def timestamp(value: str):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("Expected timezone")
    return result


def normalize(raw, provider, reference_at, planning):
    """Admit an entire fictional batch or return no records."""
    def result(status, reason, rows=None):
        return {"provider": provider, "status": status, "reason": reason,
                "records": rows or [], "live_connection": False, "policy": POLICY}
    if provider not in PROVIDERS:
        return result("rejected_example", "unsupported_provider")
    if raw is None:
        return result("unavailable_example", "missing_fixture")
    try:
        batch = Batch.model_validate(raw)
        observed = timestamp(batch.observed_at)
        reference = timestamp(reference_at)
    except (ValidationError, ValueError, TypeError):
        return result("rejected_example", "invalid_batch")
    if batch.provider != provider:
        return result("rejected_example", "provider_mismatch")
    age = reference - observed
    if age < timedelta(0):
        return result("rejected_example", "future_timestamp")
    if age > MAX_AGE:
        return result("stale_example", "outside_fixture_freshness_window")
    id_key, kind_key, owner_key = FIELDS[provider]
    expected = {row["id"]: row for row in planning["resources"] if row["provider"] == provider}
    rows, seen = [], set()
    for record in batch.records:
        if set(record) != set(FIELDS[provider]) or any(not v.strip() for v in record.values()):
            return result("rejected_example", "invalid_record_shape")
        ident = record[id_key]
        if ident in seen:
            return result("rejected_example", "duplicate_record")
        seen.add(ident)
        planned = expected.get(ident)
        if not planned or record[kind_key] != planned["kind"] or record[owner_key] != planned["owner"]:
            return result("rejected_example", "unmatched_planning_reference")
        rows.append({"id": ident, "provider": provider, "kind": record[kind_key],
                     "owner": record[owner_key], "scope": batch.scope,
                     "observed_at": batch.observed_at, "classification": "synthetic"})
    if seen != set(expected):
        return result("rejected_example", "incomplete_fixture")
    return result("admitted_example", "matched_planning_fixture", rows)


def load_connector_fixture(path: Path):
    fixture = json.loads(path.read_text(encoding="utf-8"))
    if fixture.get("classification") != "synthetic" or fixture.get("scope") != SCOPE:
        raise ValueError("Only generated connector fixtures supported")
    timestamp(fixture["reference_at"])
    batches = fixture["batches"]
    if sorted(b["provider"] for b in batches) != sorted(PROVIDERS):
        raise ValueError("Expected one generated batch per provider")
    return fixture


def connector_report(fixture, planning):
    from copy import deepcopy
    reference = fixture["reference_at"]
    batches = {b["provider"]: b for b in fixture["batches"]}
    results = [normalize(batches[p], p, reference, planning) for p in PROVIDERS]
    first = batches["Azure"]
    duplicate = deepcopy(first)
    duplicate["records"].append(deepcopy(duplicate["records"][0]))
    mismatch = deepcopy(first)
    mismatch["records"][0]["demo_group"] = "UNMATCHED"
    missing_owner = deepcopy(first)
    missing_owner["records"][0]["demo_owner"] = ""
    extra_field = deepcopy(first)
    extra_field["records"][0]["extra_demo_field"] = "fictional"
    examples = [(f"{p} generated batch", batches[p], p, "admitted_example", "matched_planning_fixture") for p in PROVIDERS]
    examples += [
        ("Missing batch", None, "Azure", "unavailable_example", "missing_fixture"),
        ("Stale fixture", {**first, "observed_at": "2026-12-18T06:00:00Z"}, "Azure", "stale_example", "outside_fixture_freshness_window"),
        ("Future fixture", {**first, "observed_at": "2026-12-18T10:00:00Z"}, "Azure", "rejected_example", "future_timestamp"),
        ("Wrong scope", {**first, "scope": "OUTSIDE-DEMO"}, "Azure", "rejected_example", "invalid_batch"),
        ("Wrong provider", first, "AWS", "rejected_example", "provider_mismatch"),
        ("Duplicate record", duplicate, "Azure", "rejected_example", "duplicate_record"),
        ("Unmatched reference", mismatch, "Azure", "rejected_example", "unmatched_planning_reference"),
        ("Missing owner", missing_owner, "Azure", "rejected_example", "invalid_record_shape"),
        ("Unknown field", extra_field, "Azure", "rejected_example", "invalid_record_shape"),
        ("Partial batch", {**first, "records": first["records"][:1]}, "Azure", "rejected_example", "incomplete_fixture"),
        ("Non-synthetic classification", {**first, "classification": "external"}, "Azure", "rejected_example", "invalid_batch"),
    ]
    scenarios = []
    for name, raw, p, status, reason in examples:
        decision = normalize(raw, p, reference, planning)
        passed = decision["status"] == status and decision["reason"] == reason and bool(decision["records"]) == (status == "admitted_example")
        scenarios.append({"scenario": name, "expected": status, "actual": decision["status"],
                          "reason": decision["reason"], "passed": passed})
    rows = [row for result in results for row in result["records"]]
    return {
        "classification": "synthetic", "policy": POLICY, "reference_at": reference,
        "live_connections": 0, "operational_actions": 0,
        "summary": {"provider_count": len(results), "admitted_batches": sum(r["status"] == "admitted_example" for r in results),
                    "records": len(rows), "scenarios": len(scenarios), "passed": sum(s["passed"] for s in scenarios)},
        "connectors": [{"provider": r["provider"], "status": r["status"], "reason": r["reason"],
                        "record_count": len(r["records"]), "live_connection": False} for r in results],
        "inventory": rows, "scenarios": scenarios,
        "limitation": "Generated connector contracts only. Freshness uses a fixed fictional clock; no actual cloud health, compliance or connectivity.",
    }
