"""Fixed, invented business-value examples reconciled to the executive plan."""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Objective(StrictRecord):
    workstream_id: str
    objective: str = Field(min_length=1)
    metric: str = Field(min_length=1)
    unit: Literal["percent", "days"]
    direction: Literal["higher", "lower"]
    example_baseline: int = Field(ge=0)
    proposed_target: int = Field(ge=0)
    measurement_plan: str = Field(min_length=1)

class Scenario(StrictRecord):
    scenario_id: str
    example_annual_gross_benefit_aed: int = Field(ge=0)
    example_annual_operating_cost_aed: int = Field(ge=0)

class ValueFixture(StrictRecord):
    classification: Literal["hypothetical_business_value_only"]
    horizon_months: Literal[12]
    objectives: list[Objective]
    scenarios: list[Scenario]
    actual_measurement_available: Literal[False]
    budget_approved: Literal[False]
    production_approved: Literal[False]

def business_value_report(raw, executive, assessment, grc):
    fixture = ValueFixture.model_validate(raw)
    workstreams = {w["id"]: w for w in executive["workstreams"]}
    scenarios = {s["id"]: s for s in executive["scenarios"]}
    requirements = {r["id"]: r for r in assessment["requirements"]}
    if len(fixture.objectives) != len(workstreams) or {o.workstream_id for o in fixture.objectives} != set(workstreams):
        raise ValueError("Exactly one objective per executive workstream is required")
    if len(fixture.scenarios) != len(scenarios) or {s.scenario_id for s in fixture.scenarios} != set(scenarios):
        raise ValueError("Exactly one value example per planning scenario is required")
    objectives = []
    for o in fixture.objectives:
        if o.unit == "percent" and max(o.example_baseline, o.proposed_target) > 100:
            raise ValueError("Percentage examples must be in 0–100")
        if (o.proposed_target > o.example_baseline if o.direction == "higher" else o.proposed_target < o.example_baseline) is False:
            raise ValueError("Proposed target direction inconsistent")
        w = workstreams[o.workstream_id]
        refs = w["requirement_ids"]
        risk_refs = [{"id": r["id"], "title": r["title"], "band": r["band"]}
                     for r in grc["risks"] if set(refs) & set(r["requirements"])]
        objectives.append({**o.model_dump(), "workstream": w["title"], "proposed_owner": w["owner"],
                           "proposed_decision": w["decision"], "gate_ids": w["gate_ids"],
                           "requirements": [{"id": i, "evidence_status": requirements[i]["evidence_status"]} for i in refs],
                           "fictional_risk_refs": risk_refs, "observed_value": None,
                           "measurement_status": "not_measured", "target_approved": False})
    values = []
    for row in fixture.scenarios:
        s = scenarios[row.scenario_id]
        initial = s["illustrative_cost_aed"]
        operating = row.example_annual_operating_cost_aed
        benefit = row.example_annual_gross_benefit_aed
        tco = initial + operating
        if tco <= 0:
            raise ValueError("Illustrative cost must be positive")
        net = benefit - tco
        roi = Decimal(net * 100) / Decimal(tco)
        values.append({**row.model_dump(), "name": s["name"], "initial_example_cost_aed": initial,
                       "example_year_one_tco_aed": tco, "example_year_one_net_value_aed": net,
                       "example_roi_pct": str(roi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
                       "proposed_workstreams": s["workstream_ids"], "approved": False})
    return {**fixture.model_dump(exclude={"objectives", "scenarios"}),
            "scope": "Invented baseline, target and monetary inputs for architecture discussion only. No observed performance, approved SLA/SLO, investment recommendation, actual cost, realized benefit or authorized budget.",
            "currency": "AED", "objectives": objectives, "scenarios": values,
            "calculation_scope": "One-year example only: TCO = initial example cost + annual operating example; net value = gross benefit example minus TCO; simple ROI = net value / TCO × 100, rounded to two decimals. Excludes tax, financing, discounting, uncertainty and any separate FinOps amounts.",
            "summary": {"objectives": len(objectives), "scenarios": len(values), "measured_kpis": 0,
                        "proposed_decisions": len(objectives)},
            "independent_review": "pending"}

def load_business_value(path: Path, executive, assessment, grc):
    return business_value_report(json.loads(path.read_text(encoding="utf-8")), executive, assessment, grc)
