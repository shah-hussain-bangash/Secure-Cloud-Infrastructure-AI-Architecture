# Offline evaluation analysis and reporting

**19 December 2026 · SC-EVAL-V1 · Local analysis preparation only.** Source baseline `710673caee23b780f367d5ca6f795f232afac419`. No actual participants, observations, independent review or real-world business outcomes were provided.

## Purpose and boundaries

The standard-library-only [analyzer](../scripts/analyze_evaluation.py) reads a private local copy of the existing [blank template](architecture/evaluation-observation-template.csv). It calculates descriptive aggregates for the [facilitator pack](74-Facilitator-and-Evaluation-Session-Pack.md), does not modify the source, makes no network calls and emits no participant codes or individual records. The output is **private, not approved for publication**; aggregate values may still disclose information in a small sample. Consent and disclosure permission must be verified by the owner independently.

## Run locally after a consented evaluation

Copy the template into an approved private folder outside the repository. Populate only observed fictional-task measurements as described in the facilitator pack. Never commit populated observations or redirect the report into a tracked repository file.

From the repository root, point to that private file:

```powershell
.\.venv\Scripts\python.exe -m scripts.analyze_evaluation "C:\PrivateStudy\observations.csv" --planned-participants 3
```

The example is a placeholder local path, not an existing file. Default planned participant slots are three, with four tasks per slot and two variants per task. The observed code count does not verify consent. Review the report privately.

## Input and report contracts

| Area | Behavior |
|---|---|
| Schema | Exact nine-column template; SC-EVAL-V1; T1–T4; reference and portal only |
| Participants | Random 4–16 character uppercase alphanumeric study tokens (not identity or employee IDs); no codes in report |
| Matched conditions | One row per condition per participant/task; opposite orders if both present |
| Timing | For completed tasks, observed 0–120 seconds with up to three decimal places, yes/no correctness and nonnegative whole-number rework; incomplete seconds and correctness blank |
| Coverage | Planned slots/pairs, observed code count, recorded attempts, missing planned attempts, matched/complete/correct paired counts; consent count remains unknown |
| Completion | Completed / recorded attempts by condition; withdrawals and timeouts counted explicitly |
| Correctness | Correct / completed by condition; missing denominators produce null, not zero rates |
| Timing comparison | Median seconds per condition on complete correct matched pairs; median of paired reference-minus-portal differences (not difference of medians) |
| Rework | Total and median over attempts with recorded counts plus denominator; missing counts excluded and disclosed |
| Privacy | No individual records, identifiers, input values or filenames echoed by the structured report/validation errors; no public eligibility decision |

The 120-second cap follows the facilitator pack's suggested cap; decide it before collection. Changing scenario or cap requires a versioned protocol change, not silently reusing this analyzer. The comparison is descriptive and affected by order, recall, sample and task-selection effects.

## Verification

Executed on local Linux, Python 3.12.16, on the existing application reference plus the analyzer and new tests. No dependencies were added.

| Check | Observed result |
|---|---|
| Full Python unittest discovery | 207/207 passed in 2.257 seconds |
| New analyzer unit tests | 12/12 passed (included in 207) |
| Blank template CLI | Zero recorded attempts; null paired time; consent count unknown |
| Invalid header CLI | Exit 2, redacted validation error, no JSON on stdout |
| Windows replay | 207/207 passed in 10.369 seconds, Python 3.12.10; blank template contract passed; [verification](../evidence/evaluation-analysis-windows-verification.md) |
| Existing API/browser verification | Historical 25/25 local report GETs; 48/48 sampled Edge checks at prior application revision; not rerun |

[Regression tests](../tests/test_evaluation_analysis.py) use generated rows only, testing paired arithmetic, missing observations, invalid fields, duplicate/order constraints, denominator definitions and output privacy. Generated test values are not participant data and are not a measured case study.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.analyze_evaluation docs/architecture/evaluation-observation-template.csv
```

The second command uses the intentionally empty, published template as a no-data check.

## Next actual decision

The owner must appoint an independent reviewer and arrange consented sessions. After actual authorized observations and private analysis, obtain explicit approval for any nonidentifying aggregate release and suppress small cells as appropriate. Do not publish raw rows or infer productivity, security effectiveness, production readiness, actual savings or model accuracy. **Independent approval remains pending; enterprise evaluation not started; production not approved.**
