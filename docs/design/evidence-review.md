# Evidence discovery and recoverable case entry

The evidence inventory now supports source/category searches, chronological or
ID ordering, a one-click filter reset and explicit source references in the rows.
Counts describe the filtered generated observations, not live telemetry. Clearing
filters retains the independently chosen ordering and returns focus to search.

Selecting a row carries its event into the case form, focuses the note and shows
the selected asset, source, category and UTC observation value. Changing the
selection updates that context without clearing the note. A counter reflects the
textarea's existing 500-unit browser input limit. No case is created by selection.

| Evidence state | Display | Case creation |
|---|---|---|
| Initial loading | Loading message, busy region, no current result count | Paused |
| Refreshing | Last loaded rows remain visible and explicitly marked as refreshing | Paused |
| Ready with rows | Filtered count and source context | Existing form validation and API authorization apply |
| Ready with no matches | Filter guidance and Clear filters | A previously selected loaded event remains available |
| Ready with an empty dataset | Explicit no-generated-evidence message, 0 of 0 | Paused |
| Initial failure | Unavailable message, not an invented zero count | Paused |
| Failed refresh after a load | Last-loaded label; event, filters and note retained | Paused until a successful refresh |

This is a local presentation/interaction guard, not an authorization boundary or
proof of source authenticity. The API still owns event validation, roles,
workspace binding and idempotency. Backend code, request payloads and the existing
unchanged-request retry-key contract are not modified. An in-flight submission
also prevents duplicate submit handling in the UI.

## Reproduction and evidence

Use the existing [dashboard browser runner](../../scripts/verify_dashboard_design.py)
with an installed Chrome and a fresh output directory. It runs in an owned
loopback server and temporary generated database, with outside requests blocked.
It now exercises table ordering/reset, selected provenance, note preservation,
a held/failed inventory response, refresh recovery and stale-submit prevention.

It also lets the real local API accept a generated case, replaces the browser's
response with a controlled 502 and retries the unchanged form. Request keys are
compared only in memory; the persisted case count must increase by exactly one.
An unavailable initial report and a controlled loaded-empty response are tested
separately. No real outage, production identity or external system is exercised.

Implementation `562f5ef344b9c752e0457bff9d4f0ca7eac7bb91` passed all 392 existing
unit tests locally. [Hosted run 52499292173](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52499292173)
passed **459 browser checks** at executed merge revision
`91c203f8af3e98590d9d43ca6b7df200f34e5aec`. Each of six widths verified draft
preservation, stale-submit prevention, refresh recovery and exactly one persisted
case for an interrupted successful response plus unchanged retry. Initial
unavailability and a controlled loaded-empty response were distinguished at 390px.

[Bound results](../../evidence/evidence-review-20261229.json) retain check outcomes,
browser details and screenshot hashes. Genuine [desktop inventory](../../evidence/evidence-review-20261229/inventory-desktop.png)
and [mobile case context](../../evidence/evidence-review-20261229/case-mobile.png)
were visually reviewed. No uncaught main-page errors were observed and owned
server cleanup completed. These
are sampled Chrome/fixture checks, not complete accessibility, browser-engine,
physical-device or production acceptance. The existing release and cloud gates
remain separate.
