# Azure bootstrap what-if scope intake

The existing Bicep compilation verifies definitions. The new offline intake
checks whether a captured **resource-ID-only** result is locally consistent with
the clean source revision, exact artifact bytes, target and six expected bootstrap
scopes and the four deterministic role-assignment names. It does not obtain a
provider plan or approve a deployment.

[CLI](../../scripts/nawa_plan_intake.py) Ã‚Â· [tests](../../scripts/test_nawa_plan_intake.py) Ã‚Â·
[synthetic receipt](../../evidence/nawa-plan-intake-fixture-20261223.json) Ã‚Â·
[fresh compilation receipt](../../evidence/nawa-plan-intake-compilation-20261223.json).

## Current policy

Only the initial `enableApplication=false` bootstrap is supported: one new
migration identity, one manual migration job and four secret/registry-scoped
role assignments. Runtime identity, registry, Key Vault, storage and database
remain external prerequisites. The Container App is not included in this stage.

The intake requires Incremental mode, no excluded change types, a successful
nonempty response and exactly one Create for each expected scope. Modified,
deleted, existing/redeployed, ignored, unsupported, duplicate, missing and
out-of-scope entries are rejected. Diagnostics, potential changes, pagination,
unresolved reasons and nonempty resource-property payloads also block intake.

This is deliberately narrower than a general rollout/drift reviewer. Existing
grants/resources require separate review; they are not silently accepted or removed.
The initial PR #32 intake checked UUID syntax/scope only. The current extension
also derives each expected name from the secret/registry resource ID, the
selected managed identity resource ID and the subscription role-definition ID.
It uses Python's standard UUIDv5 implementation with the documented ARM namespace
and ordered, hyphen-joined inputs. Names are identifiers, not credentials.

Before deriving them, the intake checks the existing compiled access-module ABI:
parameter forwarding, local/unconditional module scope, inner expression scope,
role variables, exact guid inputs, resource scopes and principal/role expressions.
Unsupported expression or compiler-shape changes block intake for review; this
is deliberately not a general ARM expression interpreter. Exact input case is
preserved during derivation; use the provider's canonical target identifiers in
a real capture. Resource-ID comparison itself remains case-insensitive.

A same-scope arbitrary UUID, substituted identity/role input, redirected module
or changed name expression cannot pass merely by rehashing the capture. The
synthetic fixture now uses the derived names. Earlier receipts remain historical
and are not relabeled as exact-name acceptance.

These checks establish local consistency of the compiled declarations and the
six resource IDs only. Resource-ID-only data still cannot verify returned IAM
properties, resolved principal object IDs, effective permissions or ownership.
`iam_properties_reviewed`, provider provenance/coverage and deployment approval
remain false. No provider response or actual assignment is claimed.

## Reproduce offline

Start from a clean committed checkout and use the existing pinned Bicep compiler:

```powershell
python -B -m scripts.verify_nawa_azure --compiler "<hash-checked-bicep>" --output-directory .local/plan-demo/compiled --evidence .local/plan-demo/compilation.json
$env:NAWA_PLAN_COMPILED_DIRECTORY = ".local/plan-demo/compiled"
python -B -m unittest scripts.test_nawa_plan_intake -v
python -B -m scripts.nawa_plan_intake --fixture-compiled .local/plan-demo/compiled --output .local/plan-demo/intake.json
```

The generated provider response is explicitly **synthetic**. Scope match returns
exit 0; `--require-deployable` returns 2 even for that matching fixture.
No command/API contacts Azure, creates resources or starts the manual job.
The compiler fetch, if needed, uses the existing recorded release digest.

## Import an independently captured private packet

The [bounded CLI capture command](nawa-plan-capture.md) prepares a new packet
from pinned compilation and an authorized Linux/Azure CLI session. Its actual
Azure compatibility remains unverified until live collection is available.


Protect the new ignored `.local/<packet>/` directory and its backups with the
operator's private storage controls. Only these fixed packet filenames are read:

| File | Contents |
|---|---|
| target.json | Existing preflight target schema, classified private_live_target |
| main.json | Exact compiled ARM artifact bytes for the reviewed source |
| parameters.json | Exact ARM parameter-file bytes; supported inline values only |
| what-if.json | Unfiltered ResourceIdOnly JSON; documented REST envelope or flattened CLI shape |
| capture.json | Capture metadata described below; not an approval or trusted attestation |

Capture metadata has exactly these keys: format_version (1), classification
(private_capture), source_revision, source_inputs_sha256, target_fingerprint,
template_sha256, parameters_sha256, what_if_sha256, recorded_utc,
deployment_mode (Incremental), result_format (ResourceIdOnly) and
excluded_change_types (empty list). The `checkout_context`, `fingerprint` and
`digest` helpers define the source map, canonical target hash and raw byte hashes.
The authorized capture process must record its actual invocation metadata.
This tool does not capture a plan or authenticate those assertions.

```powershell
python -B -m scripts.nawa_plan_intake --private-bundle .local/<packet> --output .local/<packet>/intake.json --require-deployable
```

Each JSON input is bounded at 2 MiB; duplicate keys, non-finite numbers and
unrecognized envelopes are rejected. Capture age is at most one hour with 30s
future clock tolerance. Source/input changes, dirty checkouts, stale captures and
output replacement block the CLI. Private inputs and output must resolve beneath
ignored local storage. Reports omit raw resource identifiers, parameter/property
values, diagnostics and provider error text. Raw packets must never be published.

## Observed verification and remaining gates

Clean implementation `3cef24626c4ae2356ff38cef5549fecc3b87451c` passed 19 new checks,
plus existing template/preflight regressions: 36 passes and three Linux
process-group skips on Windows/Python 3.14.8. Bicep 0.50.24 passed all 39 emitted
checks, both environment parameter sets and six compiler-negative cases.
The matching fixture keeps all eight approval/provenance/coverage/mutation
flags false. Require-deployable returned 2 as expected.

[Implementation Azure CI](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51317001183)
passes the 19 intake checks, four ARM/parameter test cases and 11 hosting checks,
plus compilation and controlled proxy fixtures on Python 3.12/Linux.
Later receipt-binding/private-format tests retain their own revision/results.

Checksums establish local consistency, not provider origin, authentic collection,
unfiltered completeness or compiler execution provenance. A constructed packet
can be consistent; it still cannot authorize deployment. What-if may omit resources
or stop expansion, so even a successful intake leaves coverage, IAM-property,
live inventory/owner, cost, image release and independent human review pending.
No live capture, Azure sign-in, provider validation, job execution or deployment occurred.

Next: establish the authorized Azure dev/test owner/target, collect bounded
inventory and obtain the real provider capture for independent review.
Container qualification, actual IdP/TLS and remaining release gates stay open.

References: [Microsoft what-if behavior and limits](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if),
[REST result/change schema](https://learn.microsoft.com/rest/api/resources/deployments/what-if?view=rest-resources-2025-04-01).

## Exact-name milestone (24 December 2026)

Acceptance: all six resource IDs match the reviewed bootstrap, including the four
names; changed compiled bindings or same-scope substituted names are rejected;
private identifiers stay out of reports; require-deployable stays blocked.
The existing CI intake step executes these additional regressions automatically.
Implementation results are recorded separately from the earlier PR #32 receipt.

Fresh environment checks found no usable Azure CLI account context in this
execution session. The current bounded Docker check returned a failed server
version query; it does not establish the health of shared services. Existing
private scratch/Git ownership was preserved by working in a fresh local clone.
No login, service control or ACL changes were attempted.

Reference: [Microsoft's documented guid convention](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/bicep-functions-string#guid).

[Sanitized exact-name acceptance](../../evidence/nawa-plan-exact-identities-20261224.json)
records local implementation ecead434 and its source blobs. All 33 intake tests
pass; the combined Windows suite runs 53 tests with 50 passes and three Linux-only
skips. Pinned Bicep compilation at the preceding 6fb431a passes 39 emitted checks,
both parameter sets and six negative compiler cases; IaC inputs are unchanged.
The connected GitHub API publishes equivalent tree content with distinct commit
metadata. Public PR #34 depends on #33; hosted results retain their own revision.
