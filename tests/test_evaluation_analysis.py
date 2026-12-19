"""Generated data only: regression contracts for private offline aggregation."""
import csv
import io
import json
import unittest

from scripts.analyze_evaluation import FIELDS, ObservationError, read_observations, summarize


def row(code="DEMO1", task="T1", condition="reference", order="1", outcome="completed",
        time="30", correct="yes", rework="0", version="SC-EVAL-V1"):
    return (code, task, version, condition, order, outcome, time, correct, rework)


def analyze(*rows, planned=3):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    stream.seek(0)
    return summarize(read_observations(stream), planned)


class EvaluationAnalysisTests(unittest.TestCase):
    def test_blank_template_is_not_evidence(self):
        report = analyze()
        self.assertEqual(report["coverage"]["recorded_attempts"], 0)
        self.assertEqual(report["coverage"]["unrecorded_planned_attempts"], 24)
        self.assertIsNone(report["coverage"]["consenting_participant_count"])
        self.assertIsNone(report["paired_time"]["median_reference_minus_portal_seconds"])
        self.assertIsNone(report["conditions"]["portal"]["completion"]["fraction"])

    def test_paired_medians_use_only_complete_correct_pairs(self):
        report = analyze(row(time="30"), row(condition="portal", order="2", time="10"),
                         row(code="DEMO2", order="2", time="20"),
                         row(code="DEMO2", condition="portal", order="1", time="35"),
                         row(code="DEMO3", task="T2", time="100", correct="no"),
                         row(code="DEMO3", task="T2", condition="portal", order="2", time="1"))
        self.assertEqual(report["coverage"]["matched_pairs"], 3)
        self.assertEqual(report["coverage"]["complete_matched_pairs"], 3)
        self.assertEqual(report["paired_time"]["eligible_pairs"], 2)
        self.assertEqual(report["paired_time"]["median_reference_minus_portal_seconds"], 2.5)
        self.assertEqual(report["conditions"]["reference"]["median_seconds_correct_complete_pairs_only"], 25)
        self.assertEqual(report["conditions"]["portal"]["median_seconds_correct_complete_pairs_only"], 22.5)
        self.assertEqual(report["order_among_matched_pairs"], {"reference": 2, "portal": 1})

    def test_partial_timeout_withdrawal_denominators(self):
        report = analyze(row(rework="2"), row(condition="portal", order="2", outcome="timeout", time="", correct="", rework=""),
                         row(task="T2", condition="portal", outcome="withdrawn", time="", correct="", rework="0"),
                         row(task="T3", correct="no", rework="1"))
        self.assertEqual(report["coverage"]["pairs_with_any_observation"], 3)
        self.assertEqual(report["coverage"]["matched_pairs"], 1)
        self.assertEqual(report["coverage"]["complete_matched_pairs"], 0)
        self.assertEqual(report["conditions"]["reference"]["completion"], {"numerator": 2, "denominator": 2, "fraction": 1.0})
        self.assertEqual(report["conditions"]["reference"]["correctness_among_completed"]["fraction"], 0.5)
        self.assertEqual(report["conditions"]["reference"]["rework_median_count"], 1.5)
        self.assertEqual(report["conditions"]["portal"]["outcomes"], {"completed": 0, "timeout": 1, "withdrawn": 1})
        self.assertIsNone(report["conditions"]["portal"]["correctness_among_completed"]["fraction"])
        self.assertIsNone(report["paired_time"]["median_reference_minus_portal_seconds"])

    def test_zero_and_decimal_seconds_are_observed_values(self):
        report = analyze(row(time="0.125"), row(condition="portal", order="2", time="0"))
        self.assertEqual(report["paired_time"]["median_reference_minus_portal_seconds"], 0.125)

    def test_output_has_no_codes_or_individual_rows(self):
        report = analyze(row(code="FICT1234"))
        encoded = json.dumps(report)
        self.assertNotIn("FICT1234", encoded)
        self.assertEqual(report["classification"], "private_aggregate_not_approved_for_publication")

    def test_duplicate_condition_rejected(self):
        with self.assertRaisesRegex(ObservationError, "duplicate condition"):
            analyze(row(), row())

    def test_same_order_rejected(self):
        with self.assertRaisesRegex(ObservationError, "opposite order"):
            analyze(row(), row(condition="portal"))

    def test_completed_requires_valid_measurements(self):
        for bad in ("", "NaN", "inf", "-1", "120.001", "1e1", "2.0001"):
            with self.subTest(bad=bad), self.assertRaises(ObservationError):
                analyze(row(time=bad))
        for bad in (row(correct=""), row(rework=""), row(rework="-1")):
            with self.subTest(bad=bad), self.assertRaises(ObservationError):
                analyze(bad)

    def test_incomplete_attempt_does_not_impute(self):
        for bad in (row(outcome="timeout", time="120", correct=""), row(outcome="withdrawn", time="", correct="no")):
            with self.subTest(bad=bad), self.assertRaisesRegex(ObservationError, "leave seconds and correctness blank"):
                analyze(bad)

    def test_input_validation_does_not_echo_values(self):
        for bad in (row(code="PRIVATE@EXAMPLE"), row(task="PRIVATE_VALUE"), row(version="PRIVATE_VALUE"),
                    row(condition="PRIVATE_VALUE"), row(order="3"), row(outcome="PRIVATE_VALUE")):
            with self.subTest(bad=bad), self.assertRaises(ObservationError) as ctx:
                analyze(bad)
            self.assertNotIn("PRIVATE", str(ctx.exception))

    def test_invalid_header_and_extra_columns(self):
        with self.assertRaisesRegex(ObservationError, "header"):
            read_observations(io.StringIO("private,notes\n"))
        with self.assertRaisesRegex(ObservationError, "nine columns"):
            analyze((*row(), "unexpected"))

    def test_plan_count_validation(self):
        with self.assertRaisesRegex(ObservationError, "exceeds"):
            analyze(row(), row(code="DEMO2"), planned=1)
        for count in (0, -1, True, 1001):
            with self.subTest(count=count), self.assertRaises(ObservationError):
                analyze(planned=count)


if __name__ == "__main__":
    unittest.main()
