"""Deterministic summaries of generated evidence only; not model inference."""
from datetime import datetime

VERSION = "synthetic-template-v1"

def summarize(event, asset):
    """Return a conservative contract result without external calls or free-text input."""
    result = {"provider": VERSION, "classification": "synthetic",
              "outcome": "insufficient_evidence", "summary": "",
              "evidence_refs": [], "uncertainty": "No matching generated evidence.",
              "review_topics": ["Confirm the authorized source record and scope."]}
    if not isinstance(event, dict) or not isinstance(asset, dict):
        return result
    required = ("event_id", "asset_id", "category", "observed_at", "classification")
    if any(not isinstance(event.get(k), str) or not event[k] for k in required):
        return result
    if event["classification"] != "synthetic" or event["asset_id"] != asset.get("asset_id"):
        return result
    if asset.get("environment") != "synthetic":
        return result
    if event["category"] not in {"posture-review", "compliance-review", "source-freshness"}:
        return result
    try:
        if datetime.fromisoformat(event["observed_at"]).tzinfo is None:
            return result
    except ValueError:
        return result
    result.update(outcome="draft", evidence_refs=[event["event_id"]],
                  summary=f"Generated record {event['event_id']} refers to {event['asset_id']}, category {event['category']}, observed {event['observed_at']}. This is a synthetic example, not a verified incident.",
                  uncertainty="No external observation or independent confirmation; no remediation is recommended.",
                  review_topics=["Confirm the generated evidence reference.", "Record the limits of this example."])
    return result

def regression_suite(fixture):
    """Small deterministic regression set, not an LLM evaluation."""
    events = fixture["events"]
    assets = {a["asset_id"]:a for a in fixture["assets"]}
    cases = [(f"valid-{i+1}",e,assets[e["asset_id"]],"draft") for i,e in enumerate(events)]
    first=events[0]; asset=assets[first["asset_id"]]
    cases += [
        ("missing-event",None,asset,"insufficient_evidence"),
        ("missing-asset",first,None,"insufficient_evidence"),
        ("mismatched-asset",first,{"asset_id":"UNMATCHED","environment":"synthetic"},"insufficient_evidence"),
        ("unknown-category",{**first,"category":"unknown"},asset,"insufficient_evidence"),
        ("invalid-timestamp",{**first,"observed_at":"not-a-date"},asset,"insufficient_evidence"),
        ("missing-reference",{**first,"event_id":""},asset,"insufficient_evidence"),
        ("non-synthetic",{**first,"classification":"external"},asset,"insufficient_evidence")]
    details=[]
    for name,event,asset,expected in cases:
        answer=summarize(event,asset)
        expected_refs=[event["event_id"]] if expected=="draft" else []
        details.append({"scenario":name,"expected":expected,"actual":answer["outcome"],
                        "passed":answer["outcome"]==expected and answer["evidence_refs"]==expected_refs})
    return {"classification":"synthetic","provider":VERSION,"evaluation":"deterministic contract regression",
            "total":len(details),"passed":sum(d["passed"] for d in details),"scenarios":details,
            "limitation":"Not an AI accuracy, model quality, or production security evaluation."}
