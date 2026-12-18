"""Read-only illustrative service performance planning, not monitoring."""
import json
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Availability(StrictRecord):
    eligible_minutes: int = Field(gt=0)
    unavailable_minutes: int = Field(ge=0)

class Capacity(StrictRecord):
    demand_units: int = Field(ge=0)
    capacity_units: int = Field(gt=0)

class Service(StrictRecord):
    service_id: str
    availability_target_bps: int = Field(ge=1, le=10000)
    availability_example: Availability | None
    capacity_example: Capacity | None
    proposed_improvement: str = Field(min_length=1)

class Fixture(StrictRecord):
    classification: Literal["hypothetical_service_performance_only"]
    capacity_review_threshold_pct: int = Field(ge=1, le=100)
    services: list[Service]
    live_monitoring: Literal[False]
    actual_measurement_available: Literal[False]
    service_targets_approved: Literal[False]
    production_approved: Literal[False]

def percent(numerator, denominator):
    return str((Decimal(numerator * 100) / Decimal(denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def performance_report(raw, itsm, continuity):
    fixture = Fixture.model_validate(raw)
    catalog = {r["service_id"]: r for r in itsm["services"]}
    recovery = {r["id"]: r for r in continuity["services"]}
    if len(fixture.services) != len(catalog) or {s.service_id for s in fixture.services} != set(catalog) or set(recovery) != set(catalog):
        raise ValueError("Exactly one example per service catalog and continuity reference")
    rows = []
    for s in fixture.services:
        av, cap = s.availability_example, s.capacity_example
        observed = utilization = None
        av_state = capacity_state = "unknown"
        if av is not None:
            if av.unavailable_minutes > av.eligible_minutes:
                raise ValueError("Unavailable minutes cannot exceed eligible minutes")
            available = av.eligible_minutes - av.unavailable_minutes
            observed = percent(available, av.eligible_minutes)
            # Compare exact integers, not rounded display values.
            av_state = "within_example_target" if available * 10000 >= s.availability_target_bps * av.eligible_minutes else "below_example_target"
        if cap is not None:
            utilization = percent(cap.demand_units, cap.capacity_units)
            capacity_state = "review_example" if cap.demand_units * 100 >= fixture.capacity_review_threshold_pct * cap.capacity_units else "below_example_threshold"
        service = catalog[s.service_id]
        rec = recovery[s.service_id]
        ack = Counter(r["outcome"] for r in itsm["reviews"] if r["service_id"] == s.service_id)
        rows.append({**s.model_dump(), "service": service["service"], "proposed_owner": service["owner"],
                     "availability_target_pct": percent(s.availability_target_bps, 10000),
                     "example_availability_pct": observed, "availability_state": av_state,
                     "example_demand_to_capacity_pct": utilization, "capacity_state": capacity_state,
                     "acknowledgement_target_minutes": service["example_ack_minutes"],
                     "acknowledgement_example_counts": {k: ack[k] for k in ("within_example_target", "above_example_target", "unknown")},
                     "recovery_tabletop_outcome": rec["outcome"], "rto_target_minutes": rec["rto_minutes"],
                     "rpo_target_minutes": rec["rpo_minutes"], "actual_observed_availability_pct": None,
                     "actual_observed_capacity_pct": None, "improvement_status": "proposed_only"})
    a = Counter(r["availability_state"] for r in rows)
    c = Counter(r["capacity_state"] for r in rows)
    return {**fixture.model_dump(exclude={"services"}), "services": rows,
            "scope": "Invented service availability and workload capacity examples; no actual monitoring, SLA compliance, tested recovery, measured utilization, authorization or infrastructure changes.",
            "calculation_scope": "Availability = (eligible minutes minus unavailable minutes) / eligible minutes × 100. Capacity ratio = invented demand units / invented capacity units × 100. Exact comparisons precede display rounding. Missing inputs remain unknown; capacity review threshold is inclusive and illustrative.",
            "summary": {"services": len(rows), "availability_within_example": a["within_example_target"],
                        "availability_gap_example": a["below_example_target"], "availability_unknown": a["unknown"],
                        "capacity_review_examples": c["review_example"], "capacity_unknown": c["unknown"],
                        "actual_measurements": 0}}

def load_service_performance(path: Path, itsm, continuity):
    return performance_report(json.loads(path.read_text(encoding="utf-8")), itsm, continuity)
