# NAWA Azure workload definitions: compiled review only

[main.bicep](main.bicep) is separate from the existing Azure foundation.
It maps the [NAWA contract v2](../../../../workloads/nawa/contract.json) to two
local modules: [access](access.bicep) and [runtime](runtime.bicep).
This is configuration for review, not a provider-validated plan or deployed service.

The next review prerequisite is the [bounded read-only Azure metadata preflight](../../../../docs/operations/azure-metadata-preflight.md). Its 16 hosted tests use synthetic fixtures and a controlled CLI shim; actual cloud metadata and ownership remain unverified.

The [offline bootstrap what-if intake](../../../../docs/operations/nawa-plan-intake.md)
now checks a capture against exact source/artifact/target bindings and the six
create-only scopes when enableApplication=false. It does not contact Azure or
approve provider coverage, IAM properties, ownership, cost or deployment.

## Declared resources and inputs

| Definition | Scope and behavior |
|---|---|
| Dedicated migration managed identity | New identity for the manual migration job, separate from the existing application identity |
| Three Key Vault Secrets User assignments | Two logical-secret scopes for the application identity (runtime DB, OIDC client); one different logical-secret scope for the migration identity |
| Migration AcrPull assignment | Pull at the existing registry scope; assumes classic registry RBAC, as in the foundation |
| Manual migration job | Existing API image, only migration DATABASE_URL secret reference, no evidence mount, one completion, zero retries and 600-second timeout |
| Conditional Container App | API/web/worker, one replica, internal-only HTTPS ingress to web port 8080, explicit HTTP probes and 30-second termination budget |

There are **seven leaf definitions**. All registry, foundation runtime identity,
managed environment, Key Vault/secrets, registered Azure Files share and PostgreSQL
dependencies are external existing resources. No database, share, registry, vault,
secret value, DNS record or subscription-wide role is created by this workload.

**enableApplication=false only omits the Container App resource.** Applying the
defaults would still declare the migration identity, four role assignments and
manual job. Creating the job does not execute it. In incremental mode, omitting an
existing app does not stop/delete it. This parameter is not a shutdown switch.
No apply/start/delete command or authenticated cloud step is included.

All example inputs are compile-only placeholders. Resource ownership, existing
role assignments, RBAC permission modes, resource availability and secret versions
have not been queried. A matching name is not ownership evidence.

## Identity, secrets and storage

The application identity must already have the correct registry pull grant.
The migration identity receives its own registry grant. Each secret reference is
version-pinned; no DB URL or OIDC secret value is passed through Bicep or output.
Key Vault must already use the RBAC permission model. Role propagation and actual
allow/deny behavior remain untested.

Logical-secret RBAC scope includes that secret's versions; it does not enforce
version-specific authorization. The three runtime containers share the application
identity. Omitting the OIDC secret from the worker environment is minimization,
not independent per-container identity isolation. Existing identity permissions
may be broader than these new assignments and require inventory.

Runtime and migration secret names and identity names must differ. Their actual
PostgreSQL credentials/roles must be separately provisioned and tested; different
reference names do not prove different database privileges. Treat migration-job
start permission as privileged and keep it away from runtime identities and
ordinary application users.

Only API/worker mount /app/.data from an existing environment AzureFile registration.
UID/GID 10001 and file/directory modes are requested in mount options. These are
definitions, not proof of storage permissions, concurrent access, backup restoration
or retention. Storage account keys are not read or configured by this template.
The web container receives no evidence mount.

The Nginx overlay now uses standard /tmp for PID/cache/temp writes and logs only
method, status, bytes and duration. It no longer needs Docker-only UID-owned
/var/run and /var/cache/nginx mounts. This log format does not establish privacy
for the application or worker's own logs.

## Reproduce without an Azure account

On Linux x64 / Python 3.12, from a fresh checkout:

```bash
python -m scripts.verify_nawa_contract --output .local/nawa-azure/contract.json
python -m unittest scripts.test_nawa_hosting -v
python -m scripts.fetch_bicep_compiler --new-directory .local/nawa-bicep
python -m scripts.verify_nawa_azure --compiler .local/nawa-bicep/bicep --output-directory .local/nawa-azure/compiled --evidence .local/nawa-azure/validation.json
NAWA_COMPILED_TEMPLATE=.local/nawa-azure/compiled/main.json NAWA_COMPILED_PARAMETERS=.local/nawa-azure/compiled/dev.parameters.json python -m unittest scripts.test_nawa_azure -v
python -m scripts.verify_nawa_proxy --output .local/nawa-azure/adapters.json
```

The existing standalone Bicep v0.50.24 release hashes are verified before execution.
All modules are local and compilation uses --no-restore. No Azure CLI sign-in,
provider validate, what-if, migration or resource operation occurs. The optional
--require-deployable verifier mode exits 2; compilation never grants authorization.

Dev/test .bicepparam fixtures contain no real owner, registered client, promoted
image or secret. The verifier checks exact emitted resource inventory, secret/role
boundaries, topology/probes, manual migration, deterministic compilation, both
parameter sets and invalid literal cases. Semantic parameter and compiled-ARM
mutations test restrictions beyond Bicep's type checks.

The native compiled review template and fixture parameter JSON are CI artifacts
with 14-day retention, reproducible from the pinned commit/compiler. They are not
live Azure plan output. Do not put real sensitive plan/state or credentials into
those published artifact paths.

## Corrections from the previous hosting contract

Contract v1's startup failure counts (30/32) exceeded the selected API's documented
maximum of 10. Contract v2 uses API/web delay 30s, period 30s, threshold 10; worker
delay 40s, period 40s, threshold 8. Their configured nominal windows remain 300/320s.
These scheduling values are not measured startup guarantees or recovery objectives.
Liveness/readiness remain period 10s and threshold 3. Regressions reject the old
out-of-range counts and unsupported periods/delays. No deployment used v1.

## Observed compilation and adapter results

[Tested revision 97d9fa0](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/97d9fa0d412865a5a3cbe00686fe74c38f8d8219)
passed [hosted run 50998529984](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/50998529984):
**39 workload checks**, seven semantic parameter checks per environment, six
compiler-negative literal cases, and three tests exercising 16 unsafe ARM plus nine
semantic parameter mutations. Contract v2 passed 28 checks and 11 unit/process tests
including 23 unsafe configuration mutations. All 23 controlled Docker/HTTP adapter
checks passed using only writable /tmp for the non-root web overlay.

The hash-checked Bicep 0.50.24 compiler emitted the same template twice.
Its canonical JSON SHA-256 was
b68a84661533d3b4dc57b98fb9cd61808c4ba69d969f6206137643a0021864e7.
This is repeatability in the recorded Linux run, not cross-platform reproducibility
or provider validation. Early verifier syntax/ARM-representation failures are
retained in the [sanitized evidence](../../../../evidence/nawa-azure-workload-acceptance.json).

No Azure sign-in, validate, what-if, migration execution or deployment occurred.
The Docker backend/worker remain controlled fixtures; actual NAWA image acceptance
and all external deployment gates are pending.

## Review, rotation, rollback and outstanding approval

Before any authorized deployment, obtain the real resource inventory, accountable
owner, region/quota/policy, private image promotion/access, OIDC registration, network
and verified PostgreSQL TLS/timeouts/roles. Verify the Azure Files registration and
UID behavior. Review current pricing, data/log retention, budget alerts, exact
parameters and provider-side what-if. These inputs remain unavailable.

The always-running runtime requests total 1.75 vCPU / 3.5 GiB in the definition;
this is not a capacity test or a pricing estimate. Review app runtime, registry,
database, persistent files, Key Vault and telemetry charges. The definition does
not create a budget alert or promise that platform limits cap spending.

After approval, migration must be explicitly started and its schema verified at
c12500000004 before enabling API/worker creation. A later application release needs
a new releaseId/revision suffix. Secret configuration is app-scoped: changing a
version reference alone does not prove existing processes loaded it. Pair reviewed
secret/image/config changes with a new releaseId and verify the resulting revision.

For rollback, review compatible prior image digests, exact secret versions and
configuration, then use a fresh releaseId. Image rollback alone does not restore
app-scoped secrets or data/schema. This job only upgrades; no automatic DB downgrade
or restore is provided. Reconcile restored permissions under quarantine before
reopening any recovered workspace.

Do not use complete-mode deletion or remove shared resources as cleanup. In
incremental mode, old role assignments may survive name changes; review and remove
only verified owned grants with separate authorization. No cleanup/deletion is run.

References:
[Container Apps API](https://learn.microsoft.com/azure/templates/microsoft.app/2025-07-01/containerapps),
[Jobs API](https://learn.microsoft.com/azure/templates/microsoft.app/2025-07-01/jobs),
[Key Vault RBAC](https://learn.microsoft.com/azure/key-vault/general/rbac-guide),
[Secrets and revisions](https://learn.microsoft.com/azure/container-apps/manage-secrets),
[ARM deployment modes](https://learn.microsoft.com/azure/azure-resource-manager/deployment-modes).
