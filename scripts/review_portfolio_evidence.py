"""Read-only consistency checks for the published synthetic portfolio evidence.

This checks the saved Phase 19/20 portfolio snapshot, not current runtime quality,
independent provenance, production readiness, or actual security/compliance.
Only fixed repository-local records are read; no network or running service is used.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import struct


ROOT = Path(__file__).resolve().parent.parent
EXPECTED_STATUS = {"local_verified": 9, "rehearsal_only": 7, "proposed": 11}
STATUS_MAP = {"L": "local_verified", "R": "rehearsal_only", "P": "proposed"}
QUALITY_FILES = {
    "Linux": "evidence/phase19-quality-results.json",
    "Windows": "evidence/phase19-windows-quality-results.json",
}
BROWSER_FILES = {
    "phase16": ("evidence/browser-acceptance-results.json", 12),
    "phase18": ("evidence/phase18-browser-results.json", 6),
}


def review(root=ROOT):
    root = Path(root)
    checks = {}
    details = {}

    def read_json(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    def check(name, predicate):
        checks[name] = bool(predicate)

    endpoint_sets = {}
    for platform, path in QUALITY_FILES.items():
        record = read_json(path)
        prefix = platform.lower()
        tests = record["tests"]
        release = record["integrated_release"]
        decision = record["decision"]
        performance = release["performance"]
        measurements = performance["results"]
        endpoints = {m["endpoint"] for m in measurements}
        endpoint_sets[platform] = endpoints
        check(prefix + "_test_totals",
              record["platform"] == platform and tests["run"] == 86
              and tests["successful"] is True
              and all(tests[k] == 0 for k in ("failures", "errors", "skipped",
                                             "expected_failures", "unexpected_successes")))
        check(prefix + "_integrated_and_scenario_totals",
              len(release["checks"]) == 16 and all(v is True for v in release["checks"].values())
              and sum(v["passed"] for v in release["scenario_counts"].values()) == 58
              and sum(v["total"] for v in release["scenario_counts"].values()) == 58
              and all(v["passed"] == v["total"] for v in release["scenario_counts"].values()))
        check(prefix + "_measurement_counts",
              len(measurements) == len(endpoints) == 12
              and all(m["samples"] == 30 for m in measurements)
              and sum(m["samples"] for m in measurements) == performance["sample_count"] == 360
              and performance["highest_p95_ms"] == max(m["p95_ms"] for m in measurements))
        check(prefix + "_recovery_and_scope",
              release["recovery"]["payloads_equal"] is True and release["recovery"]["integrity"] == "ok"
              and record["classification"] == release["classification"] == "synthetic"
              and release["production_ready"] is False and decision["production_ready"] is False
              and decision["local_reference_accepted"] is True and len(decision["criteria"]) == 6
              and all(v is True for v in decision["criteria"].values()))
        details[platform] = {"tests": tests["run"], "checks": len(release["checks"]),
                             "samples": performance["sample_count"], "endpoints": len(endpoints)}

    check("same_measured_endpoint_set", endpoint_sets["Linux"] == endpoint_sets["Windows"])
    browsers = {}
    for name, (path, total) in BROWSER_FILES.items():
        record = read_json(path)
        check(name + "_browser_totals", record["passed"] == record["total"] == total
              and len(record["checks"]) == total and all(v is True for v in record["checks"].values())
              and record["classification"] == "synthetic" and record["production_ready"] is False)
        browsers[name] = record["total"]
    details["browser_check_totals"] = browsers

    catalog = read_json("fixtures/architecture-governance.json")
    rows = catalog["requirements"]
    status_counts = dict(Counter(row["status"] for row in rows))
    check("requirements_totals", len(rows) == len({r["id"] for r in rows}) == 27
          and status_counts == EXPECTED_STATUS and len({r["domain"] for r in rows}) == 11
          and catalog["classification"] == "synthetic")
    matrix = (root / "docs/architecture/requirements-traceability.md").read_text(encoding="utf-8")
    matches = re.findall(r"^\| ([A-Z]+-\d+) \| (.*?) \| (.*?) \| ([LRP]) \|", matrix, flags=re.M)
    expected = {r[0]: (r[1], r[2], STATUS_MAP[r[3]]) for r in matches}
    actual = {r["id"]: (r["domain"], r["requirement"], r["status"]) for r in rows}
    check("requirements_matrix_matches", len(matches) == len(expected) == 27 and expected == actual)
    gates = catalog["gates"]
    check("delivery_gates_unapproved", [g["id"] for g in gates] == [f"G{i}" for i in range(6)]
          and gates[-1]["status"] == "not_approved")
    details["requirements"] = {"total": len(rows), "status_counts": status_counts, "gate_count": len(gates)}

    gallery = root / "evidence/screenshots"
    markdown = (gallery / "README.md").read_text(encoding="utf-8")
    names = set(re.findall(r"\]\(([^/()]+\.png)\)", markdown))
    check("gallery_reference_count", len(names) == 9
          and {"01-overview.png", "09-architecture-governance.png"} <= names)
    valid_images = {}
    for name in sorted(names):
        path = gallery / name
        if not path.is_file():
            valid_images[name] = False
            continue
        with path.open("rb") as f:
            header = f.read(24)
        valid_images[name] = (len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n"
                              and header[12:16] == b"IHDR"
                              and all(n > 0 for n in struct.unpack(">II", header[16:24])))
    check("gallery_png_headers_present", bool(valid_images) and all(valid_images.values()))
    phase16_images = set(read_json(BROWSER_FILES["phase16"][0])["screenshots"])
    check("phase16_screenshots_indexed", len(phase16_images) == 7 and phase16_images <= names)
    details["gallery"] = {"referenced": len(names), "valid_png_headers": sum(valid_images.values())}

    return {"classification": "synthetic", "review_type": "saved_evidence_consistency_only",
            "recorded_utc": datetime.now(timezone.utc).isoformat(),
            "checks": checks, "passed": sum(checks.values()), "total": len(checks), "details": details,
            "independent_review_completed": False, "production_ready": False,
            "scope": "Checks stored totals, labels, agreement and image headers; does not authenticate historical evidence or execute application tests."}


if __name__ == "__main__":
    try:
        result = review()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"review_type": "saved_evidence_consistency_only",
                          "error": type(error).__name__, "passed": False,
                          "independent_review_completed": False, "production_ready": False}, indent=2))
        raise SystemExit(1)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
