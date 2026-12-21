# Offline cloud snapshot comparison

The dashboard adds a local upload workflow around the generated cloud planning domain. It compares declared snapshots using fictional Azure/AWS/GCP field names and a fixed scenario clock. It does not call vendor APIs, discover accounts or change cloud resources. R06 authorized live-cloud acceptance remains open.

## Workflow

Download the generated catalog/example, or compare the example directly. For imported JSON, use the current catalog ID, the fictional scope/classification and provider fields, and declare each batch complete or partial. The workspace shows provider decisions, four summary cards and the six known generated resource assessments. Filter the resource table by provider; export a private report or clear it.

The example intentionally contains one changed Azure owner, one Azure catalog omission and one unexpected Azure identifier; a partial AWS batch; and a stale GCP batch. Its summary is one unchanged, one changed, one absent from a declared complete upload, one not observed in a partial upload, two unassessed, and one unexpected record in a fresh compared batch.

The comparison is exact and case-sensitive. Identifiers are not silently trimmed or normalized. Uploaded owner/kind changes return controlled changed-field names rather than the supplied values. Unexpected identifiers are counted but not returned. Resource rows contain only IDs already present in the generated catalog.

## Completeness and freshness

- Fresh, complete batch: absent catalog entries are labelled missing_from_complete. This means absent from a self-declared complete upload; it does not establish resource deletion.
- Fresh, partial batch: absent entries are labelled not_observed_in_partial and receive no missing-resource inference.
- Stale, future or absent batch: all known resources for that provider remain not_assessed. Unexpected-record counts remain null for unassessed batches.
- Unexpected totals cover fresh compared batches only. Known-state totals reconcile to the six catalog resources.

Freshness uses the generated connector fixture's reference_at and inclusive one-hour window, not the workstation clock or actual cloud health. Every record is shape-validated even when its batch is stale; invalid input rejects the whole comparison. Source authorization, uploaded-origin declarations and completeness claims are unverified. The report always leaves resource_deletion_established, production_ready and enterprise_release_approved false.

## Bounded input and APIs

GET /api/cloud-snapshots/catalog and GET /api/cloud-snapshots/example require normal authentication in bearer mode. Catalog can_compare enables analyst/admin comparison controls. POST /api/cloud-snapshots/compare requires analyst or admin access, the configured workspace claim when enabled, and application/json. Viewer/reviewer-only roles cannot compare.

The API limits the actual streamed body to 128 KiB. The root has exactly format_version (strict integer 1), catalog_id (current lowercase 64-character ID), input_origin (generated_example or unverified_import), and batches (one to three unique providers).

Each batch has provider, classification: synthetic, scope: CAMPUS-DEMO-A, timezone-aware observed_at (up to 64 characters), completeness: complete/partial, and records (zero to twenty). Each record has exactly the three fictional provider keys listed by the catalog. Values must be nonblank strings of 1-128 characters; resource IDs must be unique within a provider. Empty complete and empty partial batches preserve their distinct meanings.

Duplicate JSON keys/providers/IDs, extra fields, wrong types/scope/classification, malformed timestamps and excess input are rejected. UTF-8 with an optional BOM is supported. Invalid input returns generic 422 without reflecting it, changed catalog returns 409, excess bytes 413 and unsupported content type 415. Responses use no-store.

The catalog hash binds generated planning, policy identifier, field mappings and fixed clock; it is not an executable signature, source authorization or independent attestation. Native vendor payloads require a separately authorized adapter and are not accepted by this fictional schema.

## Privacy and interaction

Reports omit raw records, unknown IDs, uploaded values and observed timestamps; they include controlled states, known generated IDs, enum completeness and aggregate counts. The fixed public scenario clock remains visible. Imported data is processed transiently and not saved in the application database. This does not promise secure erasure or control browser/host diagnostics.

Clear, refresh and session changes discard the page report. Generation checks prevent late results from repopulating cleared or less-privileged views. File input clears after processing. Keyboard example comparison moves focus to the results heading when the user has stayed at the trigger; user focus moved elsewhere is preserved. Error completion restores the trigger when necessary.

See [executed verification](../evidence/cloud-snapshot-verification.md). Programmatic browser/keyboard checks do not supply human assistive-technology or physical-device acceptance. Integrations remain disconnected and spending stays at zero.
