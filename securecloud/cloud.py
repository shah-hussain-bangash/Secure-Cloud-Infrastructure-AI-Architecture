"""Fictional planning inventory only; no provider clients or external connections."""
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

class Resource(BaseModel):
    id: str
    provider: Literal["Azure", "AWS", "GCP"]
    kind: str
    owner: str
    environment: Literal["sandbox example"]
    health: Literal["Available example", "Review due example", "Unknown example"]
    monthly_aed: int = Field(ge=0)

def load_cloud_fixture(path: Path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw["classification"] != "synthetic" or raw["currency"] != "AED":
        raise ValueError("Expected synthetic AED planning fixture")
    rows = [Resource.model_validate(r).model_dump() for r in raw["resources"]]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate fictional resource")
    raw["resources"] = rows
    return raw

def summarize_cloud(data):
    by_provider = []
    for provider in ("Azure","AWS","GCP"):
        resources = [r for r in data["resources"] if r["provider"] == provider]
        by_provider.append({"provider":provider,"resource_count":len(resources),
                            "monthly_aed":sum(r["monthly_aed"] for r in resources)})
    health = {label: sum(r["health"]==label for r in data["resources"])
              for label in ("Available example","Review due example","Unknown example")}
    return {"classification":"synthetic","currency":data["currency"],
            "cost_basis":data["cost_basis"],"providers":by_provider,
            "resource_count":len(data["resources"]),"health_counts":health,
            "monthly_aed":sum(r["monthly_aed"] for r in data["resources"]),
            "recovery_plan_count":len(data["recovery_plans"]),
            "recovery_rehearsal":"not performed","live_connections":0}
