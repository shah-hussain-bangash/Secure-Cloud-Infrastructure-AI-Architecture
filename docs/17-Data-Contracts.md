# Data Contracts & Synthetic Dataset

**SecureCloud AI | Phase 2 document 17 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Contract conventions
Versioned, minimized synthetic records. IDs are fictional and do not identify real devices, people, sites or networks. Use UTC timestamps, explicit source labels and observation vs ingestion times. No credentials, raw personal logs, video or personal tracking.

| Record | Required conceptual fields |
|---|---|
| Asset | asset_id, tenant_ref, kind, owner_group, environment, source_ref, observed_at |
| Event | event_id, asset_id, source_ref, category, severity_label, observed_at, classification |
| Case | case_id, linked_event_ids, owner_group, state, revision |
| Draft | case_id, revision, summary, evidence_refs, uncertainty, outcome, model_version |
| Review | case_id, draft_revision, reviewer_ref, decision, rationale, recorded_at |
| Control evidence | control_ref, owner_group, observed_at, evidence_ref, status |
| Source health | source_ref, status, last_success_at, reason_category |

## Validation expectations
Required fields present; allowed categories are documented; timestamps parse; IDs are stable within the generated dataset; unknown source categories are labeled or rejected; duplicate records counted; links resolve to permitted data. Classification is synthetic by default; authorized pilot data requires a separate reviewed contract and approved retention. Avoid mixing real and synthetic datasets.

## Fixture dataset
See [campus-demo.json](fixtures/campus-demo.json). Contains fictional cloud posture, endpoint compliance and facility feed-health metadata, plus an illustrative duplicate and malformed event case for intake tests. Synthetic severity labels describe test categories, not actual threats.

## Planned expected outcomes
The fixture contains three distinct valid events, one repeated event, and one incomplete event. A future intake test should report accepted=3, duplicate=1, rejected=1. Expected counts are a design assertion, not a test result. Use exact generated IDs for traceability; add larger datasets later for performance and AI evaluation.
