"""Decision contracts for local synthetic release quality."""
import copy
import unittest
from scripts.verify_release import verify_release
from scripts.quality_gate import MINIMUM_TESTS, evaluate_gate


class QualityGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = verify_release()
        cls.tests = {"run": MINIMUM_TESTS, "successful": True, "failures": 0, "errors": 0,
                     "skipped": 0, "expected_failures": 0, "unexpected_successes": 0}

    def test_local_pass_never_approves_production(self):
        decision = evaluate_gate(self.tests, self.result)
        self.assertTrue(decision["local_reference_accepted"])
        self.assertFalse(decision["production_ready"])
        self.assertTrue(all(decision["criteria"].values()))

    def test_missing_tests_and_skips_block(self):
        for updates in ({"run": 0}, {"run": MINIMUM_TESTS - 1}, {"skipped": 1}, {"errors": 1}, {"successful": False}):
            with self.subTest(updates=updates):
                self.assertFalse(evaluate_gate({**self.tests, **updates}, self.result)["local_reference_accepted"])

    def test_missing_release_blocks(self):
        self.assertFalse(evaluate_gate(self.tests, None)["local_reference_accepted"])

    def test_missing_or_failed_integrated_check_blocks(self):
        for value in (None, False):
            report = copy.deepcopy(self.result)
            if value is None:
                report["checks"].pop("identity_limitation_visible")
            else:
                report["checks"]["identity_limitation_visible"] = value
            self.assertFalse(evaluate_gate(self.tests, report)["local_reference_accepted"])

    def test_missing_measurement_or_recovery_blocks(self):
        report = copy.deepcopy(self.result)
        report["performance"]["results"].pop()
        self.assertFalse(evaluate_gate(self.tests, report)["local_reference_accepted"])
        report = copy.deepcopy(self.result)
        report["recovery"]["payloads_equal"] = False
        self.assertFalse(evaluate_gate(self.tests, report)["local_reference_accepted"])

    def test_scenario_and_scope_mismatch_block(self):
        report = copy.deepcopy(self.result)
        report["scenario_counts"]["identity_policy"]["passed"] -= 1
        self.assertFalse(evaluate_gate(self.tests, report)["local_reference_accepted"])
        report = copy.deepcopy(self.result)
        report["production_ready"] = True
        self.assertFalse(evaluate_gate(self.tests, report)["local_reference_accepted"])
