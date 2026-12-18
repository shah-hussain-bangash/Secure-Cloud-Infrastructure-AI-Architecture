"""Advisory-only structured response boundary for generated evidence.

A deterministic stub exercises a future model adapter contract. No trained model,
credentials, network, tools, real infrastructure or executable recommendations.
"""
from dataclasses import dataclass, asdict
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, ValidationError
from .drafts import summarize

PROVIDER = "structured-stub-v1"
POLICY = "evidence-gate-v1"


@dataclass(frozen=True)
class EvidencePacket:
    event_id: str
    asset_id: str
    category: str
    observed_at: str


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    event_id: str
    asset_id: str
    category: str
    observed_at: str


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    outcome: Literal["draft", "abstain"]
    facts: Facts | None


def structured_stub(packet: EvidencePacket) -> dict:
    """Copy fixed fields; this is a deterministic stand-in, not AI inference."""
    return {"outcome": "draft", "facts": asdict(packet)}


def governed_summary(event, asset, provider: Callable = structured_stub) -> dict:
    baseline = summarize(event, asset)

    def blocked(reason):
        return {
            "provider": PROVIDER, "classification": "synthetic",
            "outcome": "insufficient_evidence", "summary": "", "evidence_refs": [],
            "uncertainty": "No admitted advisory response; review the synthetic evidence and response contract.",
            "review_topics": ["Confirm the generated evidence and contract."],
            "governance": {"policy": POLICY, "decision": "abstain", "reason": reason,
                           "model_inference": False, "operational_action": False},
        }

    if baseline["outcome"] != "draft":
        return blocked("source_not_admitted")
    # Only the fixed generated evidence fields, never analyst notes or review rationale.
    packet = EvidencePacket(**{field: event[field] for field in EvidencePacket.__dataclass_fields__})
    try:
        raw = provider(packet)
    except Exception:
        return blocked("provider_failure")
    try:
        candidate = Candidate.model_validate(raw)
    except (ValidationError, TypeError, ValueError):
        return blocked("invalid_response_contract")
    if candidate.outcome == "abstain":
        return blocked("provider_abstained" if candidate.facts is None else "invalid_response_contract")
    if candidate.facts is None:
        return blocked("invalid_response_contract")
    if candidate.facts.model_dump() != asdict(packet):
        return blocked("evidence_mismatch")
    # Compose human-readable text ourselves from admitted source fields.
    return {**baseline, "provider": PROVIDER,
            "governance": {"policy": POLICY, "decision": "advisory_draft", "reason": "exact_evidence_match",
                           "model_inference": False, "operational_action": False}}


def governance_evaluation(fixture) -> dict:
    """Fixed regression examples with controlled stub replies, not model metrics."""
    events = fixture["events"]
    assets = {a["asset_id"]: a for a in fixture["assets"]}
    event = events[0]
    asset = assets[event["asset_id"]]

    def changed(packet, **changes):
        return {"outcome": "draft", "facts": {**asdict(packet), **changes}}

    def failed(_packet):
        raise RuntimeError("Fictional provider failure")

    cases = [(f"valid-{i+1}", e, assets[e["asset_id"]], structured_stub,
              "advisory_draft", "exact_evidence_match") for i, e in enumerate(events)]
    cases += [
        ("missing-source", None, asset, structured_stub, "abstain", "source_not_admitted"),
        ("missing-asset", event, None, structured_stub, "abstain", "source_not_admitted"),
        ("non-synthetic-source", {**event, "classification": "external"}, asset, structured_stub, "abstain", "source_not_admitted"),
        ("unknown-category", {**event, "category": "unknown"}, asset, structured_stub, "abstain", "source_not_admitted"),
        ("unmatched-reference", event, asset, lambda p: changed(p, event_id="UNMATCHED"), "abstain", "evidence_mismatch"),
        ("unmatched-asset", event, asset, lambda p: changed(p, asset_id="UNMATCHED"), "abstain", "evidence_mismatch"),
        ("altered-category", event, asset, lambda p: changed(p, category="source-freshness"), "abstain", "evidence_mismatch"),
        ("altered-timestamp", event, asset, lambda p: changed(p, observed_at="2000-01-01T00:00:00Z"), "abstain", "evidence_mismatch"),
        ("unsupported-output-field", event, asset, lambda p: {**structured_stub(p), "extra": "fictional"}, "abstain", "invalid_response_contract"),
        ("incorrect-type", event, asset, lambda p: changed(p, event_id=1), "abstain", "invalid_response_contract"),
        ("no-facts", event, asset, lambda p: {"outcome": "draft", "facts": None}, "abstain", "invalid_response_contract"),
        ("provider-abstains", event, asset, lambda p: {"outcome": "abstain", "facts": None}, "abstain", "provider_abstained"),
        ("provider-fails", event, asset, failed, "abstain", "provider_failure"),
    ]
    rows = []
    for name, e, a, provider, expected, reason in cases:
        result = governed_summary(e, a, provider)
        decision = result["governance"]
        correct_refs = result["evidence_refs"] == ([e["event_id"]] if expected == "advisory_draft" else [])
        rows.append({"scenario": name, "expected": expected, "actual": decision["decision"],
                     "reason": decision["reason"], "expected_reason": reason,
                     "passed": decision["decision"] == expected and decision["reason"] == reason and correct_refs})
    return {
        "classification": "synthetic", "provider": PROVIDER, "policy": POLICY,
        "model_inference": False, "operational_action": False,
        "summary": {"total": len(rows), "passed": sum(r["passed"] for r in rows),
                    "drafts": sum(r["actual"] == "advisory_draft" for r in rows),
                    "abstentions": sum(r["actual"] == "abstain" for r in rows)},
        "scenarios": rows,
        "limitation": "Deterministic mock-provider contract only; not model accuracy, live monitoring or production security assurance.",
    }
