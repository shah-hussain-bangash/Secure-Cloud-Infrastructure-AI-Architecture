"""Fictional tabletop comparison; no backup, recovery or infrastructure operations."""
import json
from pathlib import Path


def load_continuity_fixture(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def continuity_report(data):
    if set(data) != {"classification", "dataset", "as_of", "services"} or data["classification"] != "synthetic" or data["dataset"] != "campus-continuity-tabletop-v1":
        raise ValueError("Expected the bundled fictional continuity scenario.")
    services = data["services"]
    ids = {s["id"] for s in services}
    if ids != {"DEMO-DATA", "DEMO-APP", "DEMO-EUC", "DEMO-FAC"} or len(services) != len(ids):
        raise ValueError("Expected four unique fictional services.")
    graph = {s["id"]: s["dependencies"] for s in services}
    for dependencies in graph.values():
        if len(dependencies) != len(set(dependencies)) or not set(dependencies) <= ids:
            raise ValueError("Invalid fictional dependencies.")
    pending, complete = set(), set()

    def visit(service_id):
        if service_id in pending:
            raise ValueError("Circular fictional dependency.")
        if service_id in complete:
            return
        pending.add(service_id)
        for dependency in graph[service_id]:
            visit(dependency)
        pending.remove(service_id)
        complete.add(service_id)

    for key in graph:
        visit(key)

    rows = []
    for service in services:
        if service["backup_evidence"] not in ("Plan documented (example)", "Review due (example)", "Not supplied"):
            raise ValueError("Invalid fictional backup evidence label.")
        targets = (service["rto_minutes"], service["rpo_minutes"])
        if any(type(value) is not int or value <= 0 for value in targets):
            raise ValueError("Positive integer planning targets required.")
        exercise = service["exercise"]
        if exercise is None:
            outcome = "not_rehearsed"
        else:
            values = (exercise["elapsed_minutes"], exercise["loss_minutes"])
            if any(type(value) is not int or value < 0 for value in values):
                raise ValueError("Nonnegative fictional exercise inputs required.")
            outcome = "targets_met_example" if all(v <= t for v, t in zip(values, targets)) else "target_gap_example"
        rows.append({**service, "outcome": outcome})
    outcomes = {row["id"]: row["outcome"] for row in rows}
    for row in rows:
        row["dependency_review_suggested"] = any(outcomes[d] != "targets_met_example" for d in row["dependencies"])
    return {
        "classification": "synthetic", "dataset": data["dataset"], "as_of": data["as_of"],
        "scope": "Invented tabletop inputs and planning targets only. No actual restore, tested RTO/RPO assurance, service availability or production approval.",
        "production_approved": False,
        "summary": {key: sum(r["outcome"] == key for r in rows) for key in ("targets_met_example", "target_gap_example", "not_rehearsed")},
        "services": rows,
    }
