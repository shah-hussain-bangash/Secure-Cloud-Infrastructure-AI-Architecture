"""Repeatable local synthetic quality gate. No deployment or external access."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import unittest

from scripts.environment_check import audit_environment

ROOT = Path(__file__).resolve().parent.parent
MINIMUM_TESTS = 89


def evaluate_gate(tests: dict, release: dict | None) -> dict:
    """Require executed tests and the expected full local verification contract."""
    from scripts.verify_release import API_PATHS, SAMPLES
    release = release or {}
    checks = release.get("checks", {})
    scenarios = release.get("scenario_counts", {})
    recovery = release.get("recovery", {})
    performance = release.get("performance", {})
    measurements = performance.get("results", [])
    checks_expected = {
        "portal_and_static_assets_available", "generated_inventory_expected",
        "cloud_planning_reconciles", "governed_draft_and_revision",
        "superseded_revision_not_reviewable", "exact_revision_review",
        "draft_review_does_not_approve_case", "aggregate_counts_match",
        "aggregate_excludes_fictional_free_text", "revision_history_retained",
        "identity_limitation_visible", "all_get_api_contracts_available",
        "all_api_payloads_match_after_restore", "restored_sqlite_integrity",
        "portable_migration_checks", "all_fixed_scenarios_match",
    }
    expected_scenarios = {"legacy_assistant": 10, "identity_policy": 18,
                          "governed_response": 16, "cloud_connector": 14}
    criteria = {
        "test_suite": tests.get("run", 0) >= MINIMUM_TESTS and tests.get("successful") is True
                      and all(tests.get(k) == 0 for k in ("failures", "errors", "skipped",
                                                        "expected_failures", "unexpected_successes")),
        "integrated_checks": set(checks) == checks_expected and all(v is True for v in checks.values()),
        "fixed_scenarios": set(scenarios) == set(expected_scenarios)
                           and all(scenarios[k].get("passed") == scenarios[k].get("total") == n
                                   for k, n in expected_scenarios.items()),
        "api_measurement_coverage": len(measurements) == len(API_PATHS)
                                    and {m.get("endpoint") for m in measurements} == set(API_PATHS)
                                    and all(m.get("samples") == SAMPLES for m in measurements)
                                    and performance.get("sample_count") == SAMPLES * len(API_PATHS),
        "disposable_recovery": recovery.get("payloads_equal") is True and recovery.get("integrity") == "ok",
        "synthetic_scope": release.get("classification") == "synthetic"
                           and release.get("production_ready") is False,
    }
    return {
        "criteria": criteria,
        "local_reference_accepted": all(criteria.values()),
        "production_ready": False,
        "scope": "Local synthetic reference quality only. No security, compliance, deployment, or business-outcome certification."
    }


def run_quality_gate(require_reference_environment=False) -> dict:
    environment = audit_environment()
    if require_reference_environment and not environment["reference_environment_matches"]:
        return {"classification": "synthetic", "recorded_utc": datetime.now(timezone.utc).isoformat(),
                "environment": environment, "execution": "blocked_before_test_discovery",
                "tests": {"run": 0, "successful": False},
                "decision": {"local_reference_accepted": False, "production_ready": False,
                             "reason": "Reference environment does not match; no tests executed."}}
    from scripts.verify_release import verify_release
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    test_result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    tests = {"run": test_result.testsRun, "successful": test_result.wasSuccessful(),
             "failures": len(test_result.failures), "errors": len(test_result.errors),
             "skipped": len(test_result.skipped),
             "expected_failures": len(test_result.expectedFailures),
             "unexpected_successes": len(test_result.unexpectedSuccesses)}
    release, release_error = None, None
    if tests["successful"]:
        try:
            release = verify_release()
        except Exception as error:
            release_error = type(error).__name__
            print("Integrated rehearsal failed:", error, file=sys.stderr)
    return {"classification": "synthetic", "recorded_utc": datetime.now(timezone.utc).isoformat(),
            "platform": platform.system(), "python": platform.python_version(),
            "environment": environment,
            "tests": tests, "integrated_release": release, "integrated_release_error": release_error,
            "decision": evaluate_gate(tests, release)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional report file; must not already exist")
    parser.add_argument("--require-reference-environment", action="store_true",
                        help="Refuse execution unless Python 3.12 and direct pinned requirements match")
    args = parser.parse_args()
    report = run_quality_gate(args.require_reference_environment)
    rendered = json.dumps(report, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as file:
            file.write(rendered)
    print(rendered)
    return 0 if report["decision"]["local_reference_accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

