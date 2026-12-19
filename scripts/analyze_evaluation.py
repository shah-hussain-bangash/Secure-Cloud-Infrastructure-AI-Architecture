"""Private, offline aggregate analysis for SC-EVAL-V1; no network or writes."""
import argparse
import csv
import json
import re
import statistics
from decimal import Decimal, InvalidOperation


FIELDS = (
    "participant_code", "task_id", "scenario_version", "condition",
    "order_in_pair", "outcome", "active_seconds", "answer_correct", "rework_count",
)
TASKS = ("T1", "T2", "T3", "T4")
CONDITIONS = ("reference", "portal")
OUTCOMES = ("completed", "timeout", "withdrawn")
VERSION = "SC-EVAL-V1"
TASK_CAP_SECONDS = Decimal("120")


class ObservationError(ValueError):
    """Public-safe diagnostic: never include input values or participant IDs."""


def fail(line, reason):
    raise ObservationError(f"CSV line {line}: {reason}")


def read_observations(stream):
    reader = csv.reader(stream, strict=True)
    try:
        if tuple(next(reader, ())) != FIELDS:
            raise ObservationError("CSV header does not match the blank template")
        pairs = {}
        for row in reader:
            line = reader.line_num
            if len(row) != len(FIELDS):
                fail(line, "expected exactly nine columns")
            code, task, version, condition, order, outcome, elapsed, correct, rework = row
            # Restrict codes to locally generated tokens; never include them in output.
            if not re.fullmatch(r"[A-Z0-9]{4,16}", code):
                fail(line, "participant code must be a 4–16 character uppercase alphanumeric study token")
            if task not in TASKS or version != VERSION or condition not in CONDITIONS:
                fail(line, "invalid task, scenario version or condition")
            if order not in ("1", "2") or outcome not in OUTCOMES:
                fail(line, "invalid order or outcome")
            if outcome == "completed":
                if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3})?", elapsed):
                    fail(line, "completed attempt needs observed seconds with up to three decimal places")
                try:
                    seconds = Decimal(elapsed)
                except InvalidOperation:
                    fail(line, "invalid elapsed time")
                if not Decimal(0) <= seconds <= TASK_CAP_SECONDS:
                    fail(line, "completed time is outside the predefined 120-second cap")
                if correct not in ("yes", "no"):
                    fail(line, "completed attempt needs yes/no correctness")
            else:
                if elapsed or correct:
                    fail(line, "incomplete attempt must leave seconds and correctness blank")
                seconds = None
            if rework and not re.fullmatch(r"[0-9]{1,6}", rework):
                fail(line, "rework must be a nonnegative whole number")
            if outcome == "completed" and not rework:
                fail(line, "completed attempt needs recorded rework count, including zero")
            pair = pairs.setdefault((code, task), {})
            if condition in pair:
                fail(line, "duplicate condition for a participant/task pair")
            if pair and next(iter(pair.values()))["order"] == order:
                fail(line, "matched conditions must use opposite order values")
            pair[condition] = {
                "order": order, "outcome": outcome, "seconds": seconds,
                "correct": correct == "yes" if outcome == "completed" else None,
                "rework": int(rework) if rework else None,
            }
        return pairs
    except csv.Error:
        raise ObservationError("Malformed CSV quoting or record structure") from None


def med(values):
    return float(statistics.median(values)) if values else None


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "fraction": round(numerator / denominator, 6) if denominator else None}


def summarize(pairs, planned_participants=3):
    if type(planned_participants) is not int or not 1 <= planned_participants <= 1000:
        raise ObservationError("Planned participant count must be 1–1000")
    observed = len({code for code, _ in pairs})
    if observed > planned_participants:
        raise ObservationError("Observed participant count exceeds the declared plan")
    matched = [p for p in pairs.values() if len(p) == 2]
    complete = [p for p in matched if all(r["outcome"] == "completed" for r in p.values())]
    correct = [p for p in complete if all(r["correct"] is True for r in p.values())]
    rows = {c: [p[c] for p in pairs.values() if c in p] for c in CONDITIONS}
    by_condition = {}
    for c, attempts in rows.items():
        completed = [r for r in attempts if r["outcome"] == "completed"]
        rework = [r["rework"] for r in attempts if r["rework"] is not None]
        by_condition[c] = {
            "recorded_attempts": len(attempts),
            "outcomes": {o: sum(r["outcome"] == o for r in attempts) for o in OUTCOMES},
            "completion": ratio(len(completed), len(attempts)),
            "correctness_among_completed": ratio(sum(r["correct"] is True for r in completed), len(completed)),
            "rework_recorded_attempts": len(rework),
            "rework_median_count": med(rework),
            "rework_total_count": sum(rework) if rework else None,
            "median_seconds_correct_complete_pairs_only": med([p[c]["seconds"] for p in correct]),
        }
    recorded_attempts = sum(len(r) for r in rows.values())
    return {
        "classification": "private_aggregate_not_approved_for_publication",
        "scenario_version": VERSION,
        "scope": "Fictional task usability; not production, employee, security or model evaluation.",
        "coverage": {
            "planned_participant_slots": planned_participants,
            "observed_participant_codes": observed,
            "consenting_participant_count": None,
            "planned_pairs": planned_participants * len(TASKS),
            "pairs_with_any_observation": len(pairs),
            "matched_pairs": len(matched),
            "complete_matched_pairs": len(complete),
            "correct_complete_matched_pairs": len(correct),
            "recorded_attempts": recorded_attempts,
            "unrecorded_planned_attempts": 2 * planned_participants * len(TASKS) - recorded_attempts,
        },
        "order_among_matched_pairs": {c: sum(p[c]["order"] == "1" for p in matched) for c in CONDITIONS},
        "conditions": by_condition,
        "paired_time": {
            "eligible_pairs": len(correct),
            "median_reference_minus_portal_seconds": med([p["reference"]["seconds"] - p["portal"]["seconds"] for p in correct]),
            "scope": "Only complete, correct matched pairs; positive means portal was quicker in this sample.",
        },
        "publication": "Not authorized; reviewer must confirm consent, disclosure permission, denominators and small-cell suppression before sharing aggregates.",
        "limitations": "Small convenience sample, order/recall effects, fictional tasks; observed codes do not verify consent. Missing attempts are not imputed. No causal or savings claim.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", help="Private local copy of the observation CSV")
    parser.add_argument("--planned-participants", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
            report = summarize(read_observations(stream), args.planned_participants)
    except ObservationError as exc:
        parser.exit(2, f"Invalid observations: {exc}\n")
    except (OSError, UnicodeError):
        parser.exit(2, "Cannot read the private CSV as UTF-8.\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
