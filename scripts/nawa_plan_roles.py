"""Exact identities for the existing compiled NAWA bootstrap ABI; no ARM evaluator."""
import re
from uuid import UUID, uuid5

from scripts.azure_preflight import Blocked, prefix

ARM_GUID_NAMESPACE = UUID("11fb06fb-712d-4ddd-98c7-e71bbd588830")
SECRETS_USER = "4633458b-17de-408a-b874-0445c86b69e6"
ACR_PULL = "7f951dda-4ed3-4680-a7ca-43fe172d538d"


def need(value):
    if not value:
        raise Blocked("compiled_role_identity_contract_mismatch")


def resources(template):
    rows = template.get("resources", [])
    return list(rows.values()) if isinstance(rows, dict) else rows


def same_expression(actual, expected):
    # Whitespace differences emitted by the pinned compiler are immaterial here;
    # no arbitrary expression evaluation, reference lookup or provider call occurs.
    def compact(expression):
        return re.sub(r"'(?:[^']|'')*'|\s+", lambda token: "" if token.group().isspace() else token.group(), expression)
    return isinstance(actual, str) and compact(actual) == compact(expected)


def exact_bootstrap_ids(template, target, values):
    modules = [r for r in resources(template) if r["type"] == "Microsoft.Resources/deployments"
               and any(x["type"] == "Microsoft.Authorization/roleAssignments"
                       for x in resources(r["properties"]["template"]))]
    need(len(modules) == 1)
    module = modules[0]
    need(not ({"condition", "copy", "scope", "subscriptionId", "resourceGroup"} & set(module))
         and module["properties"]["mode"] == "Incremental"
         and module["properties"]["expressionEvaluationOptions"] == {"scope": "inner"})
    forwarded = module["properties"]["parameters"]
    for key in ("workloadName", "runtimeIdentityName", "registryName", "keyVaultName",
                "runtimeDatabaseSecretName", "migrationDatabaseSecretName", "oidcSecretName"):
        need(set(forwarded[key]) == {"value"}
             and same_expression(forwarded[key]["value"], "[parameters('" + key + "')]"))
    access = module["properties"]["template"]
    definitions = access.get("variables", {})
    for variable, role in (("secretsUserRole", SECRETS_USER), ("acrPullRole", ACR_PULL)):
        need(same_expression(definitions[variable],
             "[subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '" + role + "')]"))
    identity_expr = "resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', "
    runtime = identity_expr + "parameters('runtimeIdentityName'))"
    migration_name = "format('{0}-migration', parameters('workloadName'))"
    migration = identity_expr + migration_name + ")"
    identities = [r for r in resources(access) if r["type"] == "Microsoft.ManagedIdentity/userAssignedIdentities"]
    need(len(identities) == 1 and same_expression(identities[0]["name"], "[" + migration_name + "]")
         and "condition" not in identities[0] and "copy" not in identities[0])
    group = prefix(target)
    identity_base = group + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/"
    migration_id = identity_base + values["workloadName"] + "-migration"
    result = {"migration_identity": migration_id,
              "migration_job": group + "/providers/Microsoft.App/jobs/" + values["workloadName"] + "-migrate"}
    specs = []
    for label, secret, principal, principal_id in (
        ("runtime_database_role", "runtimeDatabaseSecretName", runtime, identity_base + values["runtimeIdentityName"]),
        ("runtime_oidc_role", "oidcSecretName", runtime, identity_base + values["runtimeIdentityName"]),
        ("migration_database_role", "migrationDatabaseSecretName", migration, migration_id)):
        scope_expr = "resourceId('Microsoft.KeyVault/vaults/secrets', parameters('keyVaultName'), parameters('" + secret + "'))"
        scope = group + "/providers/Microsoft.KeyVault/vaults/" + values["keyVaultName"] + "/secrets/" + values[secret]
        specs.append((label, scope_expr, scope, principal, principal_id, "secretsUserRole", SECRETS_USER))
    specs.append(("migration_registry_role", "resourceId('Microsoft.ContainerRegistry/registries', parameters('registryName'))",
                  group + "/providers/Microsoft.ContainerRegistry/registries/" + values["registryName"],
                  migration, migration_id, "acrPullRole", ACR_PULL))
    roles = [r for r in resources(access) if r["type"] == "Microsoft.Authorization/roleAssignments"]
    need(len(roles) == 4)
    for label, scope_expr, scope, principal, principal_id, variable, role in specs:
        matches = [r for r in roles if same_expression(r.get("scope"), "[" + scope_expr + "]")]
        need(len(matches) == 1)
        row = matches[0]
        need(set(row) <= {"type", "apiVersion", "scope", "name", "properties", "dependsOn"}
             and row["apiVersion"] == "2022-04-01"
             and same_expression(row["name"], "[guid(" + scope_expr + ", " + principal + ", variables('" + variable + "'))]"))
        properties = row["properties"]
        need(set(properties) == {"principalId", "principalType", "roleDefinitionId"}
             and properties["principalType"] == "ServicePrincipal"
             and same_expression(properties["principalId"], "[reference(" + principal + ", '2023-01-31').principalId]")
             and same_expression(properties["roleDefinitionId"], "[variables('" + variable + "')]"))
        # Standard-library UUIDv5 implements the documented ARM guid convention.
        # These names identify resources; they are not authentication secrets.
        role_id = "/subscriptions/" + target["subscription_id"] + "/providers/Microsoft.Authorization/roleDefinitions/" + role
        name = str(uuid5(ARM_GUID_NAMESPACE, "-".join((scope, principal_id, role_id))))
        result[label] = scope + "/providers/Microsoft.Authorization/roleAssignments/" + name
    return result
