# Azure reference foundation â€” local validation only

The first Azure infrastructure definition for SecureCloud AI is implemented in
[main.bicep](main.bicep). It has two local modules, explicit dev/test parameter
fixtures, a pinned standalone compiler and a generated ARM review template.

**No Azure account was queried and no resource was deployed.** This is foundation
configuration, not a functioning cloud application, cloud security acceptance or
a validated Azure deployment plan.

## Defined resource graph

| Definition | Purpose and boundary |
|---|---|
| Basic Azure Container Registry | Dedicated reference-image registry; admin account and anonymous pull disabled; public network endpoint with authentication |
| User-assigned runtime identity | Dedicated identity intended for the later workload |
| AcrPull role assignment | Service principal assignment scoped to this registry; classic registry RBAC is explicit |
| Log Analytics workspace | Thirty-day default retention, bounded daily quota, local/shared-key authentication disabled |
| Container Apps managed environment | Consumption workload profile with Azure Monitor logging destination |
| Diagnostic setting | Console/system categories route to the workspace using resource diagnostics |

The six leaf resources are packaged in two ARM nested deployments. There is no
Container App, database, model endpoint, DNS record, certificate, VNet, private
endpoint, deployment identity or GitHub federation in this milestone.
The runtime identity is defined and assigned a registry role; it has not been
attached to a running workload or tested against Azure.

The diagnostics path does not pass a workspace shared key through a module
interface or output. Only IDs, registry login-server metadata and a
workloadDeploymentIncluded=false flag are output. These are definitions, not
observed logging or identity enforcement.

## Hosting decision

| Option | Assessment for the current reference |
|---|---|
| Azure Container Apps | Proposed primary target for one containerized HTTP service with revision-based delivery |
| App Service containers | Viable simpler alternative; reconsider if web-app hosting and its deployment model satisfy all requirements |
| AKS | No current scheduling, tenancy or cluster-operational requirement justifies its additional scope |

Azure fits the owner's existing Azure experience. Portability remains an interface
and architecture concern; no duplicate AWS/GCP resource stack is implemented.

A durable database and authenticated workload must precede application deployment.
The default SQLite container profile is a local reference and must not be presented
as durable state on ephemeral Container Apps storage. A PostgreSQL deployment
profile, secret/identity lifecycle, scoped connectivity and actual provider behavior
remain pending. This is why the foundation deliberately contains no application
resource rather than silently deploying the unauthenticated fixture.

## Environment, naming and ownership

main.bicep is resource-group scoped and accepts only dev or test. These parameter
fixtures carry an explicit REVIEW-ONLY-NO-OWNER-ASSIGNED value. Replace it with an
approved ownership reference before a future cloud review; it is not a real owner.

Names are deterministic from resource group and environment, with a bounded registry
name. This is not proof of global name availability or ownership. Use an isolated,
approved resource group; inventory existing resources and inspect Azure what-if
before any changes. This work did not discover any existing Azure resources or
verify their ownership.

The location defaults to the target resource group's location. It is not a claim
that a specific UAE region has the required service/API/SKU availability or quota.
Region/residency, subscription policy and naming checks require an authorized
Azure preflight.

Bicep and ARM do not use a local Terraform state file. Actual Azure resource and
deployment state, RBAC and drift remain remote and unqueried here. No remote-state
or locking capability is invented.

## Local reproduction

The toolchain manifest pins Bicep v0.50.24 Windows/Linux x64 assets and their
official release hashes. Download into a new ignored scratch directory:

```powershell
py -3.12 -m scripts.fetch_bicep_compiler --new-directory .local/azure-bicep
py -3.12 -m scripts.verify_azure_foundation --compiler .local/azure-bicep/bicep.exe --output-directory .local/azure-validation --evidence .local/azure-validation/results.json
```

On Linux use the same fetch command with python and compiler path ending in bicep.
The native compiler needs ICU. The initial minimal-Python test image lacked it;
[the disposable compiler-test recipe](Dockerfile.compiler-check) supplies libicu76
for the isolated Linux replay. That helper is not the application image and its
OS dependencies are not part of the application wheel lock.
The verifier invokes only the standalone compiler, with external-module restore
disabled. It performs no Azure CLI, sign-in, validate, what-if or deployment call.

The verifier compiles twice, builds both parameter sets, compares the committed
[ARM review template](review/main.json), inspects the emitted resource/role/logging
boundaries, and exercises five invalid literal parameter sets. The compiler must
reject prod, unsupported retention, quota below/above the bound and empty owner
reference. These are local constraints; they cannot establish real ownership.

To update generated ARM intentionally, review the Bicep changes, run the verifier
with --write-review, inspect the generated diff, then rerun without that flag.
Do not treat generated ARM JSON as an Azure what-if result.

[Windows evidence](../../evidence/azure-foundation-verification.json) and
[network-disabled Linux evidence](../../evidence/azure-foundation-linux-verification.json).
These repository-only definitions are outside the selected application/reviewer ZIP
catalog. IaC evidence binds infrastructure files separately; the application source
ID does not cover the Azure definitions.

## Operational and cost decisions still required

These resources can incur charges even without the business workload. Review
current registry, environment, logging and retention pricing in the selected region
before authorizing creation. No numerical estimate or budget approval is supplied.

The daily log quota is an ingestion guard, not a spending guarantee. It can interrupt
logging and requires an operator decision about observability, budget alerts and
retention. The Basic registry and non-zone-redundant environment do not establish
an availability objective.

Public service endpoints are explicit. Private networking was not added without
a workload/data requirement. Runtime ingress, outbound policy, managed identity
tests, database isolation, DNS/TLS and restoration remain workload decisions.
Deploying this foundation alone does not protect an application.

A future deployer needs narrowly scoped resource permissions plus permission to
create the registry role assignment; generic Contributor alone does not grant
role-assignment administration. No deployment credential or role was created.
The runtime identity receives no subscription Contributor/Owner role.

## Review, rollback and cleanup

Before a cloud operation, an accountable owner must review the exact compiled
artifact, real subscription/resource-group inventory, policy/quota/API availability,
cost and Azure what-if. None of those cloud checks has been performed here.
There is no deployment job or apply script.

Configuration rollback means reviewing the previous Bicep revision and its what-if;
it does not restore application data or images. Any later cleanup must first
identify owned resources and review image/log retention and data dependencies.
No automated deletion, production replacement or data-recovery claim is included.

The existing release gate remains blocked by 51 high and 20 unknown OS matches.
Hosted CI is still unverified. Local compilation does not override these conditions.

References:
[Managed environment API](https://learn.microsoft.com/en-us/azure/templates/microsoft.app/2025-07-01/managedenvironments),
[Registry API](https://learn.microsoft.com/en-us/azure/templates/microsoft.containerregistry/2026-11-01/registries),
[Azure Monitor log destination](https://learn.microsoft.com/en-us/azure/container-apps/log-options),
[AcrPull role](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/containers#acrpull).
