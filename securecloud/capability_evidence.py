"""Author-maintained, revision-bound evidence records; no live provider/CI calls."""
from datetime import date
import hashlib
from pathlib import Path
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

REPOSITORY = "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture"
REGISTRY = "fixtures/capability-evidence.json"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    label: str = Field(min_length=1, max_length=100)
    kind: Literal["ci", "source", "issue"]
    url: str
    revision: str | None = None
    result: Literal["passed", "failed", "recorded", "open"]

    @model_validator(mode="after")
    def bound_reference(self):
        if self.kind == "issue":
            valid = re.fullmatch(re.escape(REPOSITORY) + r"/issues/[1-9][0-9]*", self.url)
            if not valid or self.revision is not None or self.result != "open":
                raise ValueError("Issue references need a recorded open issue")
        else:
            if not self.revision or not re.fullmatch(r"[a-f0-9]{40}", self.revision):
                raise ValueError("Source and CI references need a full reviewed revision")
            if self.kind == "ci":
                valid = re.fullmatch(re.escape(REPOSITORY) + r"/actions/runs/[1-9][0-9]*", self.url)
                if not valid or self.result not in {"passed", "failed"}:
                    raise ValueError("CI references need a recorded run result")
            else:
                prefix = REPOSITORY + "/blob/" + self.revision + "/"
                suffix = self.url.removeprefix(prefix)
                if not self.url.startswith(prefix) or not suffix or any(p in {"", ".", ".."} for p in suffix.split("/")) or not re.fullmatch(r"[A-Za-z0-9_./-]+", suffix) or self.result != "recorded":
                    raise ValueError("Source references must be immutable repository links")
        return self


class Capability(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,47}$")
    title: str = Field(min_length=1, max_length=100)
    status: Literal["implemented", "simulated", "blocked", "pending"]
    verified_scope: str = Field(min_length=1, max_length=240)
    limitation: str = Field(min_length=1, max_length=400)
    next_step: str = Field(min_length=1, max_length=400)
    evidence: list[Evidence] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def evidence_required(self):
        if self.status == "implemented" and not any(e.kind == "ci" and e.result == "passed" for e in self.evidence):
            raise ValueError("Implemented entries require scoped passing CI evidence")
        if self.status == "blocked" and not any(e.kind == "ci" and e.result == "failed" for e in self.evidence):
            raise ValueError("Blocked entries require a recorded failed gate")
        return self


class Registry(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    classification: Literal["author_recorded_capability_evidence"]
    recorded_on: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    production_approved: Literal[False]
    cloud_accepted: Literal[False]
    independent_review: Literal["pending"]
    capabilities: list[Capability] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def unique_records(self):
        date.fromisoformat(self.recorded_on)
        ids = [row.id for row in self.capabilities]
        if len(ids) != len(set(ids)):
            raise ValueError("Capability IDs must be unique")
        return self


def load_capability_evidence(root: Path) -> dict:
    """Read one bounded source file, validate all rows, return no partial success."""
    try:
        with (root / REGISTRY).open("rb") as source:
            raw = source.read(65537)
        if len(raw) > 65536:
            raise ValueError("Evidence register too large")
        registry = Registry.model_validate_json(raw)
        report = registry.model_dump(mode="json")
        report.update(available=True, registry_sha256=hashlib.sha256(raw).hexdigest(),
                      live_ci_query=False, tests_executed=False,
                      scope="Author-recorded evidence snapshot, not live CI/cloud monitoring or release approval.")
        return report
    except (OSError, ValueError):
        return {"available": False, "capabilities": [], "production_approved": False,
                "cloud_accepted": False, "independent_review": "pending", "live_ci_query": False,
                "tests_executed": False, "scope": "Evidence register unavailable. No capability acceptance is inferred."}
