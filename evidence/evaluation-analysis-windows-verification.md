# Offline evaluation analyzer — Windows replay

19 December 2026 · Windows owner machine · Python 3.12.10 · exact tested Git revision `ba0364f7724e40b0fd5be38573efa22eb83971f0`.

The connected SecureCloud checkout was on main with no tracked modifications. The expected remote URL and fetched revision were checked; the checkout fast-forwarded without force. Only the existing local synthetic test suite and published blank observation CSV were used.

| Check | Observed result |
|---|---|
| Python unittest discovery (quiet mode) | 207/207 passed in 10.369 seconds |
| Blank-template analyzer | 0 recorded attempts; null paired median; unknown consent count |
| Process result | Exit code 0 (15.58 seconds total including checkout and both checks) |

Existing Starlette TestClient deprecation warning observed; no dependency changes made. Twelve offline analyzer tests are included in the 207, not additional to it. Earlier browser and API checks remain historical; neither was replayed in this phase. No actual participant observations, private data, production environment, independent acceptance or business outcomes were accessed or established.

[Analyzer documentation](../docs/75-Offline-Evaluation-Analysis-and-Reporting.md) · [Published blank template](../docs/architecture/evaluation-observation-template.csv).
