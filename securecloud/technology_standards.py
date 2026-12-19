"""Hypothetical architecture standards and lifecycle review catalog."""
import json
import re
from collections import Counter
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

class Standard(StrictRecord):
    id: str = Field(pattern=r"^STD-DEMO-[0-9]{2}$")
    title: str = Field(min_length=1)
    category: str = Field(min_length=1)
    lifecycle: Literal["maintain","modernize","evaluate","retire_proposal"]
    decision: str = Field(pattern=r"^ADR-P17-[0-9]{2}$")
    requirement_ids: list[str] = Field(min_length=1)
    review_gate: str = Field(pattern=r"^G[0-5]$")
    review_owner: str = Field(min_length=1)
    criteria: str = Field(min_length=1)
    debt_impact: int = Field(ge=1,le=3)
    debt_effort: int = Field(ge=1,le=3)
    exception_requested: bool

class StandardsFixture(StrictRecord):
    classification: Literal["hypothetical_technology_governance_only"]
    standards: list[Standard] = Field(min_length=1)
    approved_standards: Literal[False]
    approved_exceptions: Literal[False]
    modernization_authorized: Literal[False]
    production_approved: Literal[False]

def standards_report(raw, assessment, decision_ids):
    fixture=StandardsFixture.model_validate(raw)
    reqs={r["id"]:r for r in assessment["requirements"]}
    gates={g["id"]:g for g in assessment["gates"]}
    ids=set()
    rows=[]
    for s in fixture.standards:
        if s.id in ids or s.decision not in decision_ids or s.review_gate not in gates:
            raise ValueError("Duplicate or unknown decision/gate reference")
        ids.add(s.id)
        if len(s.requirement_ids)!=len(set(s.requirement_ids)) or not set(s.requirement_ids)<=reqs.keys():
            raise ValueError("Invalid requirement reference")
        rows.append({**s.model_dump(), "requirement_evidence":[{"id":i,"status":reqs[i]["evidence_status"]} for i in s.requirement_ids],
                     "review_gate_disposition":gates[s.review_gate]["disposition"],
                     "exception_status":"pending_proposed_review" if s.exception_requested else "not_requested",
                     "standard_approved":False,"exception_approved":False,"change_authorized":False})
    counts=Counter(s.lifecycle for s in fixture.standards)
    return {**fixture.model_dump(exclude={"standards"}),"standards":rows,
            "scope":"Fictional internal technology review proposals only. Not external standards certification, current vendor lifecycle or end-of-support data, risk assessment, exception approval or authorization to modify infrastructure.",
            "debt_scope":"Invented 1–3 impact and effort ordinal examples; no measured debt or calculated business priority. Review impact and effort separately.",
            "summary":{"standards":len(rows),"maintain":counts["maintain"],"modernize":counts["modernize"],
                       "evaluate":counts["evaluate"],"retire_proposal":counts["retire_proposal"],
                       "exception_requests":sum(r["exception_requested"] for r in rows),"approved_exceptions":0}}

def load_technology_standards(path: Path, assessment, decisions_path: Path):
    decision_ids=set(re.findall(r"\bADR-P17-[0-9]{2}\b",decisions_path.read_text(encoding="utf-8")))
    return standards_report(json.loads(path.read_text(encoding="utf-8")),assessment,decision_ids)
