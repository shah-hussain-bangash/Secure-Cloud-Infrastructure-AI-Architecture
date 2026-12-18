"""Author-side review preparation, sourced from the pinned portfolio register."""
from collections import Counter
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .architecture_governance import ArchitectureCatalog

STATUS = {"L": "local_verified", "R": "rehearsal_only", "P": "proposed"}
GATES = (
    ("G0", "Business scope", "Hypothetical only"),
    ("G1", "Architecture review", "Independent review pending"),
    ("G2", "Local reference", "Prior local verification recorded"),
    ("G3", "Experience acceptance", "Partial evidence; pending"),
    ("G4", "Enterprise evaluation", "Not started"),
    ("G5", "Release decision", "Not approved"),
)

class ReviewRow(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    domain: str
    requirement: str
    evidence_status: Literal["L", "R", "P"]
    evidence_refs: list[str]
    source_next_gate: str | None
    proposed_review_owner: str = Field(min_length=1)
    review_gate: Literal["G0", "G1", "G2", "G3", "G4", "G5"]
    review_criterion: str = Field(min_length=1)
    independent_outcome: Literal["not_assessed"]
    production_approved: Literal[False]

class ReviewRegister(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    classification: Literal["local_reference_review_preparation"]
    source_revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    source_matrix: Literal["docs/architecture/requirements-traceability.md"]
    evidence_labels: dict[str, str]
    review_owner_assignments: str
    requirements: list[ReviewRow]

def assessment_report(raw: dict, catalog: ArchitectureCatalog) -> dict:
    register = ReviewRegister.model_validate(raw)
    source = {r.id: r for r in catalog.requirements}
    rows = register.requirements
    if len(rows) != len(source) or {r.id for r in rows} != set(source):
        raise ValueError("Assessment must contain exactly one row per architecture requirement")
    for row in rows:
        canonical = source[row.id]
        if (row.domain, row.requirement, STATUS[row.evidence_status]) != (
                canonical.domain, canonical.requirement, canonical.status):
            raise ValueError("Assessment evidence category or requirement differs from catalog")
        if row.evidence_status == "P":
            if row.evidence_refs or not row.source_next_gate:
                raise ValueError("Proposed requirements need a next gate, not implementation evidence")
        elif not row.evidence_refs or row.source_next_gate is not None:
            raise ValueError("Existing evidence categories require stored references")
    counts = Counter(r.evidence_status for r in rows)
    by_gate = Counter(r.review_gate for r in rows)
    gate_owners = {g.id:g.owner for g in catalog.gates}
    return {
        "classification": "synthetic_review_preparation",
        "source_revision": register.source_revision,
        "scope": "Author-side evidence references and proposed owners only. All independent outcomes are unassessed. No production approval, real controls or compliance verdict.",
        "summary": {"requirements": len(rows), "domains": len({r.domain for r in rows}),
                    "local_verified": counts["L"], "rehearsal_only": counts["R"],
                    "proposed": counts["P"], "independent_not_assessed": len(rows)},
        "gates": [{"id": key, "title": title, "disposition": disposition,
                   "proposed_owner": gate_owners[key], "linked_requirements": by_gate[key]}
                  for key, title, disposition in GATES],
        "requirements": [row.model_dump(mode="json") for row in rows],
        "independent_review": "pending",
        "enterprise_evaluation": "not_started",
        "production_approved": False,
    }

def load_assessment_report(path: Path, catalog: ArchitectureCatalog) -> dict:
    return assessment_report(json.loads(path.read_text(encoding="utf-8")), catalog)
