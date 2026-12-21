# Offline AI response evaluation verification — 21 December 2026

Historical offline-AI snapshot. Current proof files and the combined operations replay are described in [latest operations verification](operations-verification.md); the source ID and dedicated suite counts below describe the prior revision.


Selected-source ID: 7c62eb7508f6deb265c9b6b463ee988df2c4aa36ba7d8ea0c7ce5a30cca9bdf5.

The dashboard now imports bounded structured candidate replies for six generated evidence-gate cases, compares up to four fixed candidate slots, shows full-denominator policy matches/missing/errors, summarizes declared latency/cost and exports a private report. No model executes and real-model acceptance remains open.

| Executed check | Result | Scope |
| --- | --- | --- |
| Full strict reference suite | 347/347; six quality criteria passed | Python 3.12.10; zero failures, errors or skips |
| New offline API/logic tests | 26/26 | Generated contract, bounds/types, stale input, duplicate keys/IDs, privacy, permissions and unchanged database |
| Combined fixture UI | 204/204 assertions | Workbench plus offline comparison; four Chrome CSS widths |
| Combined bearer UI | 232/232 assertions | Generated analyst/admin/viewer roles; no identity provider |
| Existing keyboard replay | 248/248 assertions | Existing Python 3.14.8 / Playwright 1.65.2 controller; navigation/environment/workbench paths |
| PostgreSQL | 29/29 checks | Disposable loopback engine 18.6 / psycopg 3.3.6; cluster removed |
| Fresh reviewer ZIP | 179 source files / 182 members; manifest verified | 347/347 tests passed after temporary extraction |
| Existing loopback workspace | Generated candidates score 6/6 and 4/6 | Case payload and database bytes unchanged after restart, pilot and offline analysis |

The UI checks cover benchmark/example availability, comparison cards, missing cost, case selection, private export, omitted raw reply markers, cleared file input, invalid/stale input, pending-clear cancellation, unavailable/retry behavior, role-disabled controls and page geometry. Viewer analysis is also denied by the server. Desktop and 320-pixel result rendering were inspected visually.

Missing records remain in the six-case denominator. Reported execution errors receive no policy-match credit, even for expected abstention cases. Paired latency uses common status-ok timed rows; missing telemetry remains null. Costs/timings and input-origin labels are unverified declarations. Uploaded replies and arbitrary input strings are omitted from reports and not written to the active application database.

## Records

- [Fixture UI](offline-ai-ui/results.json)
- [Bearer UI](offline-ai-ui-bearer/results.json)
- [Keyboard replay at this source](offline-revision-keyboard-ui/results.json)
- [Strict reference proof](release-workbench-local-acceptance.json)
- [Isolated PostgreSQL proof](postgres-lab-acceptance.json)
- [Fresh ZIP extraction](delivery-package-extraction.json)
- [Existing workspace/pilot](delivery-loopback-acceptance.json)
- [Generated offline loopback analysis](offline-ai-loopback-acceptance.json)
- [Workflow, schema and interpretation](../docs/92-Offline-AI-Response-Evaluation.md)

Current verification reports stay outside the selected-source catalog to avoid self-reference. R01/R04 proofs match this selected revision; eight other enterprise gates remain pending. The keyboard suite does not cover all new upload controls and does not provide human accessibility acceptance. Automated suites overlap and are not added as independent coverage.

These are generated policy-contract checks, not representative model accuracy, controlled performance, actual billing, human evaluation, hosted CI, independent approval or production readiness. Browser/server memory and developer/transport diagnostics are outside any secure-erasure claim. Integrations stay disconnected, payment methods absent and spending at zero.
