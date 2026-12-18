"""Read-only local architecture portfolio records, not control assurance."""
from collections import Counter
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


RequirementStatus = Literal["local_verified", "rehearsal_only", "proposed"]
GateStatus = Literal["local_verified", "rehearsal_only", "proposed", "not_approved"]


class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Requirement(StrictRecord):
    id: str = Field(pattern=r"^[A-Z]+-[0-9]{2}$")
    domain: str = Field(min_length=1)
    requirement: str = Field(min_length=1)
    status: RequirementStatus
    owner: str = Field(min_length=1)
    evidence_or_gate: str = Field(min_length=1)


class Gate(StrictRecord):
    id: str = Field(pattern=r"^G[0-5]$")
    title: str = Field(min_length=1)
    owner: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    status: GateStatus


class ArchitectureCatalog(StrictRecord):
    classification: Literal["synthetic"]
    source: str = Field(min_length=1)
    requirements: list[Requirement] = Field(min_length=1)
    gates: list[Gate]

    @model_validator(mode="after")
    def check_catalog(self):
        ids = [r.id for r in self.requirements]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate requirement ID")
        if [g.id for g in self.gates] != [f"G{i}" for i in range(6)]:
            raise ValueError("Expected six ordered architecture gates")
        if self.gates[-1].status != "not_approved":
            raise ValueError("Synthetic reference cannot approve production")
        return self


def load_architecture_catalog(path: Path) -> ArchitectureCatalog:
    return ArchitectureCatalog.model_validate(json.loads(path.read_text(encoding="utf-8")))


def architecture_report(catalog: ArchitectureCatalog) -> dict:
    counts = Counter(row.status for row in catalog.requirements)
    domains = sorted({row.domain for row in catalog.requirements})
    per_domain = []
    for domain in domains:
        subset = [row for row in catalog.requirements if row.domain == domain]
        domain_counts = Counter(row.status for row in subset)
        per_domain.append({"domain": domain, "total": len(subset),
                           **{s: domain_counts[s] for s in ("local_verified", "rehearsal_only", "proposed")}})
    return {
        **catalog.model_dump(mode="json"),
        "summary": {"total": len(catalog.requirements),
                    **{s: counts[s] for s in ("local_verified", "rehearsal_only", "proposed")}},
        "domains": per_domain,
        "production_ready": False,
        "scope": "Documented portfolio evidence only; no live controls, compliance verdict, or production readiness score."
    }
