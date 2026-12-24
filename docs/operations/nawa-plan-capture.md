# Capture a private Azure bootstrap preview

The [capture command](../../scripts/nawa_plan_capture.py) connects pinned Bicep
compilation, bounded metadata collection and the existing offline plan intake.
It is configured for a later authorized Linux/Azure CLI session. Controlled tests
do not establish actual Azure transport, ownership, permissions or plan coverage.

## Prerequisites and invocation

Use the same clean committed checkout throughout capture and review. An accountable
owner must first confirm an existing dev/test target and its reference tags,
bindings and region. Prepare private `target.json` in the existing preflight
schema and a complete reviewed ARM parameter file with inline values. Keep both
under ignored `.local` storage. The public example is not a live target.

Use a reviewed Azure CLI 2.76.0 or later, an existing authorized account session
and the hash-pinned Linux x64 Bicep compiler from the committed toolchain. The
command neither downloads software nor logs in, sets an account, creates roles,
registers providers, deploys resources or starts migration jobs. Azure still
requires authorization for its preview action; do not broaden roles automatically.

```bash
python -B -m scripts.nawa_plan_capture --live \
  --target .local/azure-preflight/target.json \
  --parameters .local/azure-preflight/parameters.json \
  --compiler .local/nawa-bicep/bicep \
  --new-bundle .local/capture-001 --require-deployable
```

The parent directory must already exist. The new packet directory must not exist
and must resolve inside ignored local storage. It is created exclusively with
mode 0700; packet files use 0600. This assumes trusted local filesystem ownership,
not an OS sandbox against the same user or administrator. No path or raw provider
error is printed. Partial private packets remain after failures for operator review.

## Sequence and boundaries

1. Validate the private target and clean source; snapshot target/parameter bytes.
2. Check compiler bytes, compile tracked `main.bicep` with `--no-restore`, and
   validate bootstrap-only parameters, target bindings and compiled role identities.
3. Run the existing seven bounded metadata operations and require their checks.
4. Recheck account, source and packet bytes. Invoke only resource-group `what-if`,
   with explicit subscription, local artifact/parameter files, Incremental mode,
   ResourceIdOnly, ProviderNoRbac and JSON output without pretty printing or filters.
5. Bound preview stdout at 2 MiB plus a detection byte and execution at 180s,
   with the existing five-second owned-process cleanup wait. Recheck account,
   source and packet bytes afterwards.
6. Retain raw preview JSON privately, record byte/source/target bindings and run
   offline intake. Write `capture.json` last as the packet completion marker.

`invocation.json` describes the configured CLI process and validation level;
`preflight.json` and `intake.json` retain their separate checks. A completed
packet with diagnostics, modifications, deletions or unexpected scopes is kept
for private review but fails intake. Malformed/oversize output or changed inputs
cannot receive a completion marker. Existing packets are never replaced.

Scope match exits 0 only without `--require-deployable`; that flag always exits 2.
Capture, scope match and ProviderNoRbac do not approve deployment or verify the
deployment identity's write permissions. Provider origin, complete coverage,
returned/effective IAM, cost, images, independent review and deployment approval
remain unaccepted. What-if can omit unresolved resources; absence is not assurance.

Controlled tests use synthetic private-format inputs and explicit shim mode.
Their capture marker is `controlled_capture_not_live`, so ordinary private import
rejects it. The CLI exposes no shim, arbitrary command or extra Azure-argument option.

Never publish the packet, parameter values, identifiers, raw diagnostics or CLI
cache. Retain and remove only the newly owned packet under the operator's approved
private-storage policy. The repository publishes sanitized test observations only.

References: [Microsoft what-if and validation levels](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deploy-what-if),
[CLI flags](https://learn.microsoft.com/en-us/cli/azure/deployment/group#az-deployment-group-what-if),
[offline intake](nawa-plan-intake.md), [metadata boundaries](azure-metadata-preflight.md).

## Recorded controlled acceptance

[Sanitized receipt](../../evidence/nawa-plan-capture-controlled-20261224.json) binds
implementation 1ffe7c2 and executed merge 1ce60a0 to the source blobs.
[Run 51539903376](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51539903376)
passed all 19 capture tests and 33 intake tests without skips on Ubuntu 26.04.1
x86_64 / Python 3.12.16. The controlled executable verified eleven exact metadata/
preview vectors; the pinned compiler helper actually compiled and validated the
artifact. The workflow also passed 39 emitted checks, both parameter sets and
six compiler-negative cases. The local Windows combined suite passed 69 tests
and skipped nine Linux process/compiler cases. Timings are test-suite observations,
not cloud latency or recovery objectives. No real Azure CLI or provider was exercised.
