"""Read-only reconciliation of hypothetical delivery planning inputs."""
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Package(StrictRecord):
    gate: Literal["G0", "G1", "G2", "G3", "G4", "G5"]
    workstream: str = Field(min_length=1)
    proposed_owner: str = Field(min_length=1)
    status: str = Field(min_length=1)
    exit_artifact: str = Field(min_length=1)
    requirement_ids: list[str]
    proposed_requirements: int = Field(ge=0)
    example_low_days: int = Field(gt=0)
    example_high_days: int = Field(gt=0)

class Effort(StrictRecord):
    low: int = Field(gt=0)
    high: int = Field(gt=0)

class Provider(StrictRecord):
    provider: str
    example_cost: int = Field(ge=0)
    example_envelope: int = Field(ge=0)

class CloudCosts(StrictRecord):
    currency: Literal["AED"]
    period: Literal["monthly"]
    providers: list[Provider]
    total_cost: int = Field(ge=0)
    total_envelope: int = Field(ge=0)
    envelope_minus_cost: int
    source: Literal["docs/57-Enterprise-FinOps-and-Cloud-Cost-Governance.md"]
    excludes: str = Field(min_length=1)

class Scenario(StrictRecord):
    classification: Literal["hypothetical_planning_only"]
    source_revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    effort_unit: Literal["person-days"]
    scope: str = Field(min_length=1)
    work_packages: list[Package]
    illustrative_effort_total: Effort
    existing_fictional_cloud_costs: CloudCosts
    actual_budget_approved: Literal[False]
    production_approved: Literal[False]

def delivery_report(raw: dict, assessment: dict, finops: dict) -> dict:
    plan = Scenario.model_validate(raw)
    gates = assessment["gates"]
    if [p.gate for p in plan.work_packages] != [g["id"] for g in gates]:
        raise ValueError("Work packages must follow the complete review-gate order")
    rows = []
    for i, (p, gate) in enumerate(zip(plan.work_packages, gates)):
        linked = [r for r in assessment["requirements"] if r["review_gate"] == p.gate]
        ids = [r["id"] for r in linked]
        if len(p.requirement_ids) != len(ids) or set(p.requirement_ids) != set(ids):
            raise ValueError("Work package requirement references differ from assessment")
        if p.proposed_requirements != sum(r["evidence_status"] == "P" for r in linked):
            raise ValueError("Proposed requirement count differs from assessment")
        if p.status != gate["disposition"] or p.example_low_days > p.example_high_days:
            raise ValueError("Gate status or illustrative effort range invalid")
        rows.append({**p.model_dump(), "linked_requirements": len(ids),
                     "predecessor_gate": gates[i-1]["id"] if i else None})
    low = sum(p.example_low_days for p in plan.work_packages)
    high = sum(p.example_high_days for p in plan.work_packages)
    if (low, high) != (plan.illustrative_effort_total.low, plan.illustrative_effort_total.high):
        raise ValueError("Illustrative effort totals do not reconcile")
    costs = plan.existing_fictional_cloud_costs
    expected = {r["provider"]: (r["monthly_example_aed"], r["monthly_example_budget_aed"])
                for r in finops["providers"]}
    if len(costs.providers) != len(expected) or {p.provider: (p.example_cost, p.example_envelope)
                                                  for p in costs.providers} != expected:
        raise ValueError("Fictional provider figures differ from FinOps")
    total = sum(p.example_cost for p in costs.providers)
    envelope = sum(p.example_envelope for p in costs.providers)
    if (costs.total_cost, costs.total_envelope, costs.envelope_minus_cost) != (total, envelope, envelope-total):
        raise ValueError("Fictional cost totals do not reconcile")
    return {**plan.model_dump(), "work_packages": rows,
            "review_order_scope": "Predecessors represent proposed review order only, not approved dependencies, dates or completed gates.",
            "summary": {"gates": len(rows), "requirements": sum(r["linked_requirements"] for r in rows),
                        "proposed": sum(r["proposed_requirements"] for r in rows),
                        "example_low_days": low, "example_high_days": high},
            "independent_review": "pending", "enterprise_evaluation": "not_started"}

def load_delivery_report(path: Path, assessment: dict, finops: dict) -> dict:
    return delivery_report(json.loads(path.read_text(encoding="utf-8")), assessment, finops)
