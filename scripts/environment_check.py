"""Read-only reference environment audit; no installation or network access."""
from importlib import metadata
from pathlib import Path
import platform
import re

ROOT = Path(__file__).resolve().parent.parent
REFERENCE_PYTHON = "3.12"


def audit_environment(requirements=None, python_version=None, lookup=None):
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8") if requirements is None else requirements
    actual_python = python_version or platform.python_version()
    lookup = lookup or metadata.version
    packages, invalid = [], []
    for line in requirements.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(?:\[[A-Za-z0-9_,.-]+\])?==([A-Za-z0-9_.+!-]+)", line)
        if not match:
            invalid.append(line)
            continue
        name, expected = match.groups()
        try:
            actual = lookup(name)
        except metadata.PackageNotFoundError:
            actual = None
        packages.append({"name": name, "expected": expected, "actual": actual,
                         "matches": actual == expected})
    python_matches = ".".join(actual_python.split(".")[:2]) == REFERENCE_PYTHON
    return {"python": {"expected_minor": REFERENCE_PYTHON, "actual": actual_python,
                       "matches": python_matches}, "packages": packages,
            "unsupported_requirement_lines": invalid,
            "reference_environment_matches": bool(packages) and not invalid and python_matches
                                             and all(p["matches"] for p in packages),
            "scope": "Direct requirement versions and Python minor only; not a transitive dependency lock or hosted CI result."}
