"""Offline lifecycle/evidence-freshness rehearsal for the fixed fictional campus.

No live inventory, event detection, device administration or facility controls.
The threshold is illustrative, not a service-level or compliance requirement.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "service-lifecycle-demo.json"
DOMAINS = {"end_user_computing": ("EUC", "EUC service owner"), "facilities": ("FAC", "Facilities service owner")}
FIELDS = {"asset_id", "domain", "owner_group", "lifecycle", "declared_evidence", "source_availability", "observed_at"}
STATES = ("fresh", "stale", "unavailable", "unknown", "not_applicable")

def timestamp(value):
    d = datetime.fromisoformat(value)
    if d.tzinfo is None or d.utcoffset() is None:
        raise ValueError("Timestamp needs an explicit timezone.")
    return d.astimezone(timezone.utc)

def summarize(fixture):
    if fixture.get("classification") != "synthetic" or set(fixture) != {"classification", "dataset", "as_of", "freshness_hours", "records"}:
        raise ValueError("Only the fixed synthetic fixture contract is supported.")
    if fixture["dataset"] != "campus-service-lifecycle-rehearsal-v1" or type(fixture["freshness_hours"]) is not int or fixture["freshness_hours"] != 24:
        raise ValueError("Expected the declared illustrative dataset and 24-hour window.")
    as_of = timestamp(fixture["as_of"])
    threshold = timedelta(hours=fixture["freshness_hours"])
    seen = set()
    views = []
    for row in fixture["records"]:
        if set(row) != FIELDS or row["domain"] not in DOMAINS:
            raise ValueError("Unexpected synthetic field or domain.")
        prefix, owner = DOMAINS[row["domain"]]
        if not isinstance(row["asset_id"], str) or not re.fullmatch(prefix + r"-DEMO-LIFE-[0-9]{2}", row["asset_id"]) or row["owner_group"] != owner:
            raise ValueError("Expected fictional asset ID and owner group.")
        if row["asset_id"] in seen:
            raise ValueError("Duplicate synthetic asset ID.")
        seen.add(row["asset_id"])
        if row["lifecycle"] not in ("active", "retired", "unknown") or row["declared_evidence"] not in ("recorded", "review_due", "unknown") or row["source_availability"] not in ("available", "unavailable"):
            raise ValueError("Unexpected lifecycle or evidence label.")
        observed = None if row["observed_at"] is None else timestamp(row["observed_at"])
        # Retired assets do not enter the current freshness queue.
        # Unavailable source takes precedence over any historical observation.
        if row["lifecycle"] == "retired":
            state = "not_applicable"
        elif row["source_availability"] == "unavailable":
            state = "unavailable"
        elif observed is None or observed > as_of:
            state = "unknown"
        elif as_of - observed > threshold:
            state = "stale"
        else:
            state = "fresh"
        review = row["lifecycle"] != "retired" and (
            row["lifecycle"] == "unknown" or row["declared_evidence"] != "recorded" or state != "fresh")
        views.append({"asset_id": row["asset_id"], "domain": row["domain"], "owner_group": owner,
                      "lifecycle": row["lifecycle"], "declared_evidence": row["declared_evidence"],
                      "freshness": state, "owner_review_suggested": review})
    def counts(rows):
        age = Counter(x["freshness"] for x in rows)
        life = Counter(x["lifecycle"] for x in rows)
        return {"records": len(rows), "freshness_counts": {s: age[s] for s in STATES},
                "lifecycle_counts": {s: life[s] for s in ("active", "retired", "unknown")},
                "owner_review_suggested": sum(x["owner_review_suggested"] for x in rows)}
    return {"classification": "synthetic", "dataset": fixture["dataset"],
            "as_of": as_of.isoformat(), "illustrative_freshness_hours": fixture["freshness_hours"],
            "scope": "Fictional evidence bookkeeping only. No operational monitoring, compliance determination or incident classification.",
            "production_approved": False,
            "overall": counts(views), "by_domain": {k: counts([v for v in views if v["domain"] == k]) for k in sorted(DOMAINS)},
            "records": views}

def main():
    report = summarize(json.loads(FIXTURE.read_text(encoding="utf-8")))
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
