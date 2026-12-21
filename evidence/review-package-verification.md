# Selected reviewer package - 19 December 2026

Source baseline: `1a9407e9bc53e36e9d9c68632baf7b85baec7cb8`. This change adds the package builder, explicit file catalog, API role gate and dashboard download flow. It does not perform an independent review.

| Check | Recorded result |
|---|---|
| Full local Python regression | 252/252 passed; no errors, failures or skips |
| New package tests | 13 included in the 252 total |
| Local quality gate | All six criteria; 16 historical integrated checks and 58 fixed generated scenarios passed |
| Extracted-package regression | 252/252 passed in a fresh temporary extraction using installed local dependencies |
| Manifest verification | All 148 selected source files matched their archived sizes and checksums |
| Archive contents | 148 selected files plus three generated review documents = 151 members |
| Fixture browser suite | 124/124 sampled checks across four CSS widths |
| Bearer browser suite | 148/148 sampled checks across four CSS widths |
| Accessibility regression for new UI | 52/52 bounded category results across four CSS widths |

The browser suites overlap with earlier UI suites and are not summed as independent coverage. Widths are 1440, 768, 390 and 320 CSS pixels. Package checks include role-disabled controls, server-side analyst denial, admin session/download, ZIP response signature/type, announced content ID, unassessed status and geometry. Full ZIP member/checksum correctness is tested in Python rather than inferred from a browser download signature.

Raw records: [quality gate](review-package-final-quality-results.json), [fresh extraction](review-package-extraction-results.json), [fixture browser](review-package-ui/results.json), [bearer browser](review-package-ui-bearer/results.json), [new-UI accessibility](review-package-accessibility/results.json). Source IDs are per-snapshot values and change when selected bytes change. The extraction record binds its exact generated ZIP checksum and source ID; it does not assert equivalence to a Git commit. No generated ZIP or extraction was retained.

Tests verify deterministic ZIP bytes in the same runtime, the single-read catalog invariant, stale-source rejection, duplicate/unsupported/missing/linked-path handling, file/count/total-size bounds, excluded runtime data and all six review outcomes staying unassessed. An initial implementation reread the selected catalog after parsing it; caching its captured bytes corrected that consistency issue before final verification. The final bearer browser and extraction records identify the same selected-source snapshot.

Windows/Python 3.14.8 and locally installed dependencies were used; Python 3.12 replay remains pending. The existing Starlette TestClient deprecation warning and restricted headless Chrome constraints remain. No actual identity/cloud/model provider was contacted, no participant observations were invented, and no person was appointed or notified as a reviewer. PostgreSQL runtime, managed identity, hosted CI, manual/device accessibility and enterprise acceptance remain open.

This evidence document and these package-specific result files are outside the selected package catalog, avoiding a self-referential acceptance artifact. The bundle includes the relevant source/tests and earlier recorded evidence; reviewers can reproduce tests and consult these later results through the full repository.

