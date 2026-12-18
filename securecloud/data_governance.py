"""Fictional catalog, example data-quality arithmetic and deterministic AI assurance only."""
from collections import Counter
import json
from pathlib import Path
from .architecture_governance import architecture_report


def data_governance_report(fixture, catalog, ai_evaluation):
    if set(fixture) != {"classification","dataset","as_of","catalog"} or fixture["classification"] != "synthetic" or fixture["dataset"] != "campus-data-governance-v1":
        raise ValueError("Expected fixed fictional catalog.")
    if ai_evaluation["classification"] != "synthetic" or ai_evaluation["model_inference"] is not False or ai_evaluation["operational_action"] is not False:
        raise ValueError("Only deterministic fictional AI contract evidence is permitted.")
    refs = {r["id"]:r["status"] for r in architecture_report(catalog)["requirements"]}
    records = fixture["catalog"]
    ids = {r["id"] for r in records}
    if ids != {f"DATA-DEMO-{i:02d}" for i in range(1,6)} or len(records) != len(ids):
        raise ValueError("Expected five distinct fictional catalog records.")
    graph = {}
    rows = []
    for row in records:
        if set(row) != {"id","name","owner","classification_label","retention_days","parents","sample","requirement_ids"}:
            raise ValueError("Unexpected catalog field.")
        parents = row["parents"]
        if len(parents) != len(set(parents)) or not set(parents) <= ids:
            raise ValueError("Invalid conceptual lineage reference.")
        graph[row["id"]] = parents
        requirements = row["requirement_ids"]
        if not requirements or len(requirements) != len(set(requirements)) or not set(requirements) <= refs.keys():
            raise ValueError("Invalid architecture reference.")
        days = row["retention_days"]
        if days is not None and (type(days) is not int or days <= 0):
            raise ValueError("Positive example retention days or missing proposal required.")
        sample = row["sample"]
        if sample is None:
            outcome = "unknown"
        else:
            if set(sample) != {"total","complete","distinct"} or any(type(v) is not int for v in sample.values()):
                raise ValueError("Expected integer fictional sample counts.")
            total = sample["total"]
            if total <= 0 or not all(0 <= sample[k] <= total for k in ("complete","distinct")):
                raise ValueError("Invalid fictional sample counts.")
            outcome = "counts_match_example" if sample["complete"] == sample["distinct"] == total else "review_example"
        rows.append({**row, "quality_outcome":outcome, "retention_status":"not_supplied" if days is None else "proposed_only",
                     "evidence":[{"id":r,"status":refs[r]} for r in requirements]})
    visiting, visited = set(), set()
    def visit(key):
        if key in visiting:
            raise ValueError("Circular conceptual lineage.")
        if key not in visited:
            visiting.add(key)
            for parent in graph[key]:
                visit(parent)
            visiting.remove(key)
            visited.add(key)
    for key in graph:
        visit(key)
    counts = Counter(row["quality_outcome"] for row in rows)
    return {"classification":"synthetic","dataset":fixture["dataset"],"as_of":fixture["as_of"],
            "scope":"Fictional catalog, invented sample counts and conceptual lineage only. No actual profiling, retention enforcement, real model inference or production approval.",
            "production_approved":False,"summary":{"catalog_entries":len(rows),"quality_counts":{k:counts[k] for k in ("counts_match_example","review_example","unknown")},
            "retention_proposals":sum(r["retention_days"] is not None for r in rows),"conceptual_links":sum(len(v) for v in graph.values())},
            "catalog":rows,"ai_assurance":{"provider":ai_evaluation["provider"],"policy":ai_evaluation["policy"],
            "deterministic_contract":ai_evaluation["summary"],"model_inference":False,"production_approved":False,
            "model_quality_status":refs["AI-03"],"limitation":ai_evaluation["limitation"]}}


def load_data_governance(root: Path, catalog, ai_evaluation):
    return data_governance_report(json.loads((root/"fixtures"/"data-governance-demo.json").read_text(encoding="utf-8")),catalog,ai_evaluation)
