"""Fixed fictional risk and evidence linkage report, not a compliance assessment."""
from collections import Counter
import json
from pathlib import Path

BANDS = ("low", "moderate", "high", "very_high")


def band(score):
    return "low" if score <= 4 else "moderate" if score <= 9 else "high" if score <= 16 else "very_high"


def grc_report(fixture, workspace, architecture):
    if fixture.get("classification") != "synthetic" or fixture.get("dataset") != "campus-grc-rehearsal-v1" or set(fixture) != {"classification", "dataset", "as_of", "risks"}:
        raise ValueError("Expected fixed fictional GRC fixture.")
    if workspace.get("classification") != "synthetic" or architecture.get("classification") != "synthetic":
        raise ValueError("Expected fictional reference catalogs.")
    controls = {row["id"]: row for row in workspace["controls"]}
    requirements = {row["id"]: row for row in architecture["requirements"]}
    expected_ids = {f"GRC-DEMO-{i:02d}" for i in range(1, 9)}
    if {row["id"] for row in fixture["risks"]} != expected_ids or len(fixture["risks"]) != len(expected_ids):
        raise ValueError("Expected eight unique fictional risk IDs.")
    rows = []
    for risk in fixture["risks"]:
        if set(risk) != {"id","title","domain","likelihood","impact","control","requirements","review"}:
            raise ValueError("Unexpected fictional risk fields.")
        for value in (risk["likelihood"], risk["impact"]):
            if type(value) is not int or not 1 <= value <= 5:
                raise ValueError("Expected integer example rating between 1 and 5.")
        refs = risk["requirements"]
        if risk["control"] not in controls or not refs or len(refs) != len(set(refs)) or not set(refs) <= requirements.keys():
            raise ValueError("Invalid internal control or architecture reference.")
        control = controls[risk["control"]]
        score = risk["likelihood"] * risk["impact"]
        links = [{"id": ref, "status": requirements[ref]["status"]} for ref in refs]
        rows.append({**risk, "score": score, "band": band(score), "control_title": control["title"],
                     "control_owner": control["owner"], "control_status": control["status"], "architecture_links": links})
    ratings = Counter(row["band"] for row in rows)
    cells = []
    for impact in range(5, 0, -1):
        for likelihood in range(1, 6):
            matched = [r["id"] for r in rows if (r["impact"], r["likelihood"]) == (impact, likelihood)]
            cells.append({"impact": impact, "likelihood": likelihood, "band": band(impact * likelihood), "count": len(matched), "risk_ids": matched})
    linked_refs = {link["id"]: link["status"] for r in rows for link in r["architecture_links"]}
    counts = Counter(linked_refs.values())
    return {"classification":"synthetic", "dataset":fixture["dataset"], "as_of":fixture["as_of"],
            "scope":"Invented ratings and internal design references only; not measured risk, compliance certification, external-standard mapping or production approval.",
            "production_approved": False, "summary":{"risks":len(rows),"band_counts":{b:ratings[b] for b in BANDS},
            "linked_controls":len({r["control"] for r in rows}),"linked_requirements":len(linked_refs),
            "linked_requirement_status_counts":{s:counts[s] for s in ("local_verified","rehearsal_only","proposed")}},
            "heatmap":cells,"risks":rows}


def load_grc_report(root: Path):
    def read(name):
        return json.loads((root / "fixtures" / name).read_text(encoding="utf-8"))
    return grc_report(read("grc-demo.json"), read("workspace-demo.json"), read("architecture-governance.json"))
