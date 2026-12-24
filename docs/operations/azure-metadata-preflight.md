# Bounded Azure metadata preflight

[Collector](../../scripts/azure_preflight.py) for the
[compiled NAWA workload](../../infra/azure/workloads/nawa/README.md).
It checks prerequisites against an explicitly selected reference resource group.
It never grants deployment approval: every report has `ready_to_deploy=false`.

## Scope and decision

The existing workload uses an existing Container Apps environment, runtime managed
identity, classic-RBAC ACR and RBAC Key Vault in one region/resource group.
The collector verifies their metadata and detects collisions with the proposed
application, migration job and migration identity. It requires the group's and
four bindings' project/environment/purpose/ownerReference tags to match.
This conservative reference pattern will block shared resources with different
tags or regions; do not retag or replace them to bypass a failure.

Tag consistency is routing evidence, not proof of ownership, authorization or
effective least privilege. The owner must separately confirm the resource boundary.
Inventory is a point-in-time observation, not a lock or a substitute for a fresh
provider-validated plan and human review.

The Linux/Python 3.12 collector invokes the existing Azure CLI using argument
vectors, with explicit subscription selection and no shell. It reads the CLI
version and cached account metadata first, then performs at most five fixed ARM
GETs: resource group, its first resource-list response, selected runtime identity,
registry and vault. Unexpected tenant/subscription/cloud, disabled account or
group tag/region mismatch stops subsequent reads.

REST is used to pin API versions and retain the list's pagination indicator.
Queries project only selected metadata fields. No returned nextLink is followed;
pagination, over 200 records, missing/duplicate/out-of-scope records or any planned
create-only name collision blocks further inspection. Other existing resources
are counted for human review, never modified. Registry admin/anonymous access must
be disabled and its role mode must match the template's classic AcrPull pattern.
Vault RBAC, soft-delete and purge-protection flags must be explicitly enabled.

There are no deployment, login, account-set, provider-validate, what-if, migration,
role-write, delete, credential-list or secret-value operations. Environment/storage
child APIs are excluded because their responses can include shared keys. No Graph,
data-plane endpoint, model provider or application is contacted by this tool.
Azure CLI may refresh its normal token cache; the collector does not read that
cache or print tokens. Use a reviewed CLI installation and an existing authorized
session with only the required metadata-read permissions. Do not grant deployment
or secret-reading roles to make this preflight pass.

## Reproduce offline

No Azure CLI, Azure session, credentials or Python package installation is needed:

```bash
python -m unittest scripts.test_azure_preflight -v
python -m scripts.azure_preflight --fixture fixtures/azure-preflight/synthetic.json --output .local/azure-preflight/synthetic-report.json
```

Use a fresh output name each time. The fixture's region, IDs and names are fictional.
The offline workflow contains no Azure login or cloud credentials and uploads only
its synthetic summary with seven-day retention. Ordinary pull requests run with
contents-read permission on hosted runners, not privileged deployment runners.

## Later live metadata collection

Blocked until the tenant/subscription, existing reference resource group, region,
accountable owner and four existing binding names are confirmed. On a trusted
Linux host with an existing authorized Azure CLI session:

```bash
mkdir -p .local/azure-preflight
cp infra/azure/workloads/nawa/preflight-target.example.json .local/azure-preflight/target.json
# Privately edit every target field and set classification to private_live_target.
# Confirm dev/test scope and the accountable owner's existing tag values first.
python -m scripts.azure_preflight --live --target .local/azure-preflight/target.json --output .local/azure-preflight/private-report-001.json
```

Live target and output paths must resolve inside the repository's ignored .local
directory. The public example cannot be used as a live target. There is no fallback
from failed live reads to synthetic success. Exit 0 means only the selected metadata
conditions passed; exit 2 means blocked. Adding `--require-ready` always exits 2,
including after metadata success. No script output authorizes resource creation.

Each CLI operation has a 30-second deadline. Stdout is consumed through a pipe;
the reader accumulates at most 2 MiB plus one overflow-detection byte and requests
at most 64 KiB per read. Overflow stops the owned process group immediately;
stdout is no longer spooled into an unbounded temporary file. Stderr is discarded.
The deadline also covers an exited parent whose descendant retained stdout, and
a process that closes stdout but keeps running. Cleanup has a separate five-second
wait bound; cleanup failure blocks the result. Only the session/group created by
the reader is signaled. An empty or invalid JSON response cannot become metadata
success, and an unsuccessful operation is not added to completed labels.

This bounds the collector's accumulated raw response, not total Python/JSON memory,
OS pipe buffering, network transfer or Azure CLI/provider internal buffering.
The resource-list projection is bounded but the CLI still receives the API response.
The process transport remains Linux/POSIX only; Windows fixture/unit checks cannot
substitute for the actual hosted subprocess tests.

Reports omit raw IDs, resource/owner names, URLs and CLI error content. They record
safe check labels, counters, collector SHA-256, a target-metadata fingerprint and
the live CLI version when available. Fingerprints are correlation aids, not
anonymization, signatures or independent attestations. Review even the summary
before sharing; never upload the private target, raw Azure responses, tokens,
CLI cache, secret values, deployment plans or state.

## Observed acceptance and remaining gates

[Tested source 78a2cde](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/78a2cde167f2d6401c70a9b506ac263084150ee6)
passed [offline run 51002584057](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51002584057):
16 tests in 0.459 seconds on Ubuntu 26.04.1 x64 / Python 3.12.16.
Tests exercise invalid targets, fail-closed scope/flags/inventory, all three name
collisions, sanitized output, exclusive output creation, required-readiness exit,
a real controlled executable's seven command vectors, non-JSON/oversize/error
responses and owned-process timeout. No tests were skipped in that run.
The subprocess timeout test asserted under five seconds; no Azure latency/RTO
was measured. The passing fixture produced 26 true metadata checks while
deployment readiness and live inventory remained false.
[Sanitized evidence](../../evidence/azure-preflight-offline-acceptance.json) binds
these observations to the implementation revision.

**No Azure CLI or actual cloud transport was exercised.** The executable shim
returns already projected fixture responses; it does not establish real API/query
compatibility, Azure permissions, regional availability or current resource state.
There is no live inventory, provider validation, what-if or reviewed cloud plan.
Next: collect authorized metadata, confirm ownership, then validate exact promoted
images, effective roles, secret versions, environment storage, DB identity/access,
OIDC, network/DNS/TLS and provider policies/quotas before plan/cost/change review.
Historical OS release blockers and independent acceptance remain open.

API references: [CLI rest](https://learn.microsoft.com/en-us/cli/azure/reference-index#az-rest),
[resource-group resource list](https://learn.microsoft.com/en-us/rest/api/resources/resources/list-by-resource-group?view=rest-resources-2021-04-01),
[registry metadata and role mode](https://learn.microsoft.com/en-us/rest/api/container-registry/registries/get?view=rest-container-registry-2025-11-01).

## Streaming-bound milestone (24 December 2026)

The original transport checked output length only after process exit. This
extension enforces that documented acceptance limit during execution and removes
temporary stdout-file growth. Acceptance requires prompt overflow rejection,
correct exact-limit handling, whole-operation deadlines, cleanup of an owned
stdout-holding descendant, and survival of a separate controlled process.
Tests use disposable synthetic executables without Azure CLI, credentials or
network access. Real Azure inventory and authorization remain pending.

[Executed stream-bound evidence](../../evidence/azure-preflight-stream-20261224.json)
binds public head dc112513 and merge revision fb11e089 to source blobs and
[hosted run 51523271677](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51523271677).
Ubuntu 26.04.1 x86_64 / Python 3.12.16 passed all 22 tests without skips,
including seven controlled subprocess cases. The overflow fixture stopped after
0.016961s with a 64-byte test limit. The inherited-stdout case stopped its owned
descendant after 1.0136s with a one-second deadline and preserved a separate
controlled process. These are single test observations, not Azure latency or RTO.
Exact-limit and EOF-with-running-process cases also passed. The local Windows
combined suite passed 52 tests and skipped seven POSIX transport cases.

No Azure CLI, real account, provider API, target or cloud deployment was exercised.
The 2 MiB production limit and 30s deadline are configured bounds, not workload
capacity measurements. API publication has distinct Git commit metadata; the
published tree is checked against local content and the receipt pins code blobs.
