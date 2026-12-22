"""Compile and inspect NAWA Azure definitions locally; never sign in, plan or deploy."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
INFRA = ROOT / "infra/azure/workloads/nawa"


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def expand(value, variables):
    if isinstance(value, str):
        match = re.fullmatch(r"\[variables\('([^']+)'\)\]", value)
        return expand(variables[match[1]], variables) if match else value
    if isinstance(value, list):
        return [expand(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: expand(item, variables) for key, item in value.items()}
    return value


def leaves(template):
    variables = template.get("variables", {})
    resources = template.get("resources", [])
    for original in resources.values() if isinstance(resources, dict) else resources:
        if original["type"] == "Microsoft.Resources/deployments":
            # Nested deployments have their own variable namespace.
            yield from leaves(original["properties"]["template"])
        else:
            yield expand(original, variables)


def numeric(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    match = re.fullmatch(r"\[json\('([0-9.]+)'\)\]", value)
    if not match:
        raise ValueError("Unexpected non-constant resource quantity")
    return float(match[1])


def identity_uses(identity, parameter):
    if identity.get("type") != "UserAssigned":
        return False
    value = identity["userAssignedIdentities"]
    if isinstance(value, dict):
        expected_keys = {
            "[parameters('" + parameter + "')]",
            "[format('{0}',parameters('" + parameter + "'))]",
        }
        return len(value) == 1 and next(iter(value.values())) == {} and re.sub(r"\s+", "", next(iter(value))) in expected_keys
    expected = "[createObject(parameters('" + parameter + "'),createObject())]"
    return isinstance(value, str) and re.sub(r"\s+", "", value) == expected


def inspect_template(template, contract):
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        require(value, "Emitted NAWA template failed: " + name)
    modules = list(template["resources"].values()) if isinstance(template["resources"], dict) else template["resources"]
    runtime_module = next(r for r in modules if r["type"] == "Microsoft.Resources/deployments" and "runtimeIdentityId" in r["properties"].get("parameters", {}))
    bindings = runtime_module["properties"]["parameters"]
    check("identity_module_wiring", ".outputs.runtimeIdentityId.value" in bindings["runtimeIdentityId"]["value"]
          and ".outputs.migrationIdentityId.value" in bindings["migrationIdentityId"]["value"])
    resources = list(leaves(template))
    types = [r["type"] for r in resources]
    check("exact_seven_leaf_definitions", len(resources) == 7
          and types.count("Microsoft.ManagedIdentity/userAssignedIdentities") == 1
          and types.count("Microsoft.Authorization/roleAssignments") == 4
          and types.count("Microsoft.App/containerApps") == 1 and types.count("Microsoft.App/jobs") == 1)
    check("no_existing_service_recreation", set(types) == {
        "Microsoft.ManagedIdentity/userAssignedIdentities", "Microsoft.Authorization/roleAssignments",
        "Microsoft.App/containerApps", "Microsoft.App/jobs"})
    app = next(r for r in resources if r["type"] == "Microsoft.App/containerApps")
    job = next(r for r in resources if r["type"] == "Microsoft.App/jobs")
    check("app_default_disabled_and_conditional", template["parameters"]["enableApplication"]["defaultValue"] is False
          and app.get("condition") == "[parameters('enableApplication')]")
    check("dev_test_only_and_explicit_owner", template["parameters"]["environmentName"]["allowedValues"] == ["dev", "test"]
          and template["parameters"]["ownerReference"]["minLength"] >= 3)
    check("no_secret_values_or_cloud_key_fetches", all(p["type"] not in {"secureString", "secureObject"} for p in template["parameters"].values())
          and not any(x in json.dumps(template) for x in ("listKeys(", "getSecret(")))
    config = app["properties"]["configuration"]
    ingress = config["ingress"]
    check("internal_tls_web_ingress_only", ingress["external"] is False and ingress["allowInsecure"] is False
          and ingress["targetPort"] == 8080 and "additionalPortMappings" not in ingress
          and config["activeRevisionsMode"] == "Single")
    check("managed_registry_pull_without_password", all(set(r) == {"server", "identity"}
          for r in config["registries"]) and len(config["registries"]) == 1)
    runtime_secrets = config["secrets"]
    check("versioned_key_vault_references_only", len(runtime_secrets) == 2
          and {s["name"] for s in runtime_secrets} == {"nawa-database-url", "nawa-oidc-client-secret"}
          and all(set(s) == {"name", "keyVaultUrl", "identity"} and "SecretVersion" in s["keyVaultUrl"] for s in runtime_secrets))
    body = app["properties"]["template"]
    check("single_replica_and_bounded_termination", body["scale"] == {"minReplicas": 1, "maxReplicas": 1}
          and body["terminationGracePeriodSeconds"] == contract["platform"]["termination_grace_seconds"]
          and body["revisionSuffix"] == "[parameters(\'releaseId\')]")
    volumes = body["volumes"]
    check("existing_persistent_evidence_with_uid_mapping", len(volumes) == 1 and volumes[0]["storageType"] == "AzureFile"
          and volumes[0]["name"] == "evidence" and volumes[0]["storageName"] == "[parameters('evidenceStorageName')]"
          and volumes[0]["mountOptions"] == "uid=10001,gid=10001,dir_mode=0770,file_mode=0660")
    containers = body["containers"]
    check("exact_three_container_roles", len(containers) == 3 and {c["name"] for c in containers} == {"api", "web", "worker"})
    for expected in contract["containers"]:
        name = expected["name"]
        container = next(c for c in containers if c["name"] == name)
        check(name + "_command_and_image_interface", container["command"] == expected["command"]
              and container["image"] == "[parameters('" + name + "Image')]")
        check(name + "_resource_mapping", numeric(container["resources"]["cpu"]) == expected["resources"]["cpu"]
              and container["resources"]["memory"] == str(expected["resources"]["memory_gib"]) + "Gi")
        expected_probes = [{"type": p["type"], "httpGet": {"path": p["path"], "port": p["port"], "scheme": "HTTP"},
                            "periodSeconds": p["period_seconds"], "failureThreshold": p["failure_threshold"],
                            "timeoutSeconds": 2, **({"initialDelaySeconds": p["initial_delay_seconds"]} if p["type"] == "Startup" else {})} for p in expected["probes"]]
        check(name + "_http_probe_mapping", container["probes"] == expected_probes)
        check(name + "_provider_probe_bounds", all(1 <= p["failureThreshold"] <= 10
              and 1 <= p["periodSeconds"] <= 240 and 1 <= p["timeoutSeconds"] <= 240
              and (1 <= p["initialDelaySeconds"] <= 60 if p["type"] == "Startup" else True)
              for p in container["probes"]))
        env = {entry["name"]: entry for entry in container["env"]}
        if name == "web":
            check("web_has_no_secrets_or_evidence_mount", not env and container["volumeMounts"] == [])
        else:
            check(name + "_production_and_disconnected_environment",
                  all(env[key] == {"name": key, "value": val} for key, val in contract["shared_environment"].items())
                  and env["DATABASE_URL"] == {"name": "DATABASE_URL", "secretRef": "nawa-database-url"}
                  and container["volumeMounts"] == [{"volumeName": "evidence", "mountPath": "/app/.data"}])
            check(name + "_oidc_origin_interfaces",
                  all(env[key]["value"] == "[parameters('" + param + "')]" for key, param in (
                      ("WEB_ORIGIN", "webOrigin"), ("OIDC_ISSUER", "oidcIssuer"), ("OIDC_CLIENT_ID", "oidcClientId"))))
    worker = next(c for c in containers if c["name"] == "worker")
    api = next(c for c in containers if c["name"] == "api")
    check("oidc_secret_not_injected_into_worker", not any(e["name"] == "OIDC_CLIENT_SECRET" for e in worker["env"])
          and {"name": "OIDC_CLIENT_SECRET", "secretRef": "nawa-oidc-client-secret"} in api["env"])
    check("runtime_secret_identity_and_version_bindings", all(s["identity"] == "[parameters(\'runtimeIdentityId\')]" for s in runtime_secrets)
          and "runtimeDatabaseSecretName" in runtime_secrets[0]["keyVaultUrl"] and "oidcSecretName" in runtime_secrets[1]["keyVaultUrl"])
    jconfig = job["properties"]["configuration"]
    check("manual_bounded_migration_no_retries", jconfig["triggerType"] == "Manual"
          and jconfig["replicaTimeout"] == 600 and jconfig["replicaRetryLimit"] == 0
          and jconfig["manualTriggerConfig"] == {"parallelism": 1, "replicaCompletionCount": 1})
    check("separate_migration_identity", identity_uses(app["identity"], "runtimeIdentityId")
          and identity_uses(job["identity"], "migrationIdentityId"))
    jcontainers = job["properties"]["template"]["containers"]
    check("migration_database_only_and_no_evidence", len(jcontainers) == 1
          and jcontainers[0]["command"] == contract["migration"]["command"]
          and jcontainers[0]["env"] == [{"name": "DATABASE_URL", "secretRef": "nawa-migration-database-url"}]
          and not jcontainers[0].get("volumeMounts") and not job["properties"]["template"].get("volumes")
          and len(jconfig["secrets"]) == 1 and jconfig["secrets"][0]["name"] == "nawa-migration-database-url"
          and set(jconfig["secrets"][0]) == {"name", "keyVaultUrl", "identity"}
          and "migrationDatabaseSecretName" in jconfig["secrets"][0]["keyVaultUrl"]
          and "migrationDatabaseSecretVersion" in jconfig["secrets"][0]["keyVaultUrl"]
          and jconfig["secrets"][0]["identity"] == "[parameters(\'migrationIdentityId\')]")
    roles = [r for r in resources if r["type"] == "Microsoft.Authorization/roleAssignments"]
    secret_roles = [r for r in roles if "4633458b-17de-408a-b874-0445c86b69e6" in r["properties"]["roleDefinitionId"]]
    pull_roles = [r for r in roles if "7f951dda-4ed3-4680-a7ca-43fe172d538d" in r["properties"]["roleDefinitionId"]]
    check("only_three_secret_scopes_and_one_registry_pull", len(secret_roles) == 3 and len(pull_roles) == 1
          and all("Microsoft.KeyVault/vaults/secrets" in r["scope"] or "Microsoft.KeyVault/vaults/{0}/secrets/{1}" in r["scope"] for r in secret_roles)
          and "Microsoft.ContainerRegistry/registries" in pull_roles[0]["scope"]
          and all(r["properties"]["principalType"] == "ServicePrincipal" for r in roles))
    check("migration_and_runtime_secret_access_separate",
          sum("runtimeIdentityName" in r["properties"]["principalId"] for r in secret_roles) == 2
          and sum("userAssignedIdentities" in r["properties"]["principalId"] and "runtimeIdentityName" not in r["properties"]["principalId"] for r in secret_roles) == 1)
    outputs = expand(template["outputs"], template.get("variables", {}))
    check("review_outputs_never_approve_deployment", outputs["deploymentApproved"]["value"] is False
          and outputs["sourceRevision"]["value"] == contract["source"]["revision"]
          and set(outputs) == {"migrationJobId", "applicationCreationEnabled", "sourceRevision", "deploymentApproved"})
    return checks


def parameter_checks(parameters):
    p = parameters
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        require(value, "Review parameters failed: " + name)
    check("names_and_environment", p["environmentName"] in {"dev", "test"}
          and bool(re.fullmatch("[a-z][a-z0-9-]{2,23}", p["workloadName"]))
          and len(p["ownerReference"]) >= 3
          and bool(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,18}[a-z0-9])?", p["releaseId"])))
    names = [p[k] for k in ("runtimeDatabaseSecretName", "migrationDatabaseSecretName", "oidcSecretName")]
    check("three_distinct_secret_names", len({n.lower() for n in names}) == 3
          and all(re.fullmatch("[A-Za-z0-9-]{1,127}", n) for n in names))
    check("versioned_secret_ids", all(re.fullmatch("[a-f0-9]{32}", p[k]) for k in (
        "runtimeDatabaseSecretVersion", "migrationDatabaseSecretVersion", "oidcSecretVersion")))
    check("separate_identity_names", p["runtimeIdentityName"].lower() != (p["workloadName"] + "-migration").lower())
    check("registry_immutable_images", bool(re.fullmatch("[a-z0-9]{5,50}", p["registryName"]))
          and all(re.fullmatch(re.escape(p["registryName"]) + r"\.azurecr\.io/[a-z0-9][a-z0-9._/-]*@sha256:[a-f0-9]{64}", p[k])
                  for k in ("apiImage", "webImage", "workerImage")))
    origin, issuer = urlsplit(p["webOrigin"]), urlsplit(p["oidcIssuer"])
    check("https_oidc_and_clean_origin", all(u.scheme == "https" and u.hostname and not u.username and not u.password
          and not u.query and not u.fragment and u.port in (None, 443) for u in (origin, issuer))
          and origin.path == "" and p["oidcClientId"].strip() == p["oidcClientId"] and bool(p["oidcClientId"]))
    check("explicit_app_creation_boolean", type(p["enableApplication"]) is bool)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--require-deployable", action="store_true")
    args = parser.parse_args()
    compiler = args.compiler.resolve()
    toolchain = json.loads((ROOT / "infra/azure/toolchain.json").read_text())
    compiler_hash = hashlib.sha256(compiler.read_bytes()).hexdigest()
    require(compiler_hash in {a["sha256"] for a in toolchain["assets"]}, "Unexpected compiler bytes")
    def run(*arguments):
        return subprocess.run([str(compiler), *map(str, arguments)], capture_output=True, text=True, timeout=90)
    def good(result, label):
        require(result.returncode == 0 and not result.stderr.strip(), label + ": " + result.stderr)
    args.output_directory.mkdir(parents=True, exist_ok=True)
    compiled = args.output_directory / "main.json"
    good(run("build", INFRA / "main.bicep", "--no-restore", "--outfile", compiled), "Compile/lint")
    template = json.loads(compiled.read_text(encoding="utf-8-sig"))
    repeat = args.output_directory / "repeat.json"
    good(run("build", INFRA / "main.bicep", "--no-restore", "--outfile", repeat), "Repeat compilation")
    require(template == json.loads(repeat.read_text(encoding="utf-8-sig")), "Non-deterministic compilation")
    contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
    try:
        checks = inspect_template(template, contract)
    except ValueError as error:
        print(json.dumps({"classification": "static_template_diagnostic", "message": str(error),
              "resource_types_and_scopes": [{"type": r["type"], "scope": r.get("scope"), "identity": r.get("identity")} for r in leaves(template)]}))
        raise
    checks["repeat_compile_equal"] = True
    parameter_results = {}
    for env in ("dev", "test"):
        output = args.output_directory / (env + ".parameters.json")
        good(run("build-params", INFRA / "parameters" / (env + ".bicepparam"), "--no-restore", "--outfile", output), env + " parameters")
        values = {key: definition.get("defaultValue") for key, definition in template["parameters"].items() if "defaultValue" in definition}
        values.update({key: item["value"] for key, item in json.loads(output.read_text(encoding="utf-8-sig"))["parameters"].items()})
        parameter_results[env] = parameter_checks(values)
    negative = []
    source = (INFRA / "parameters/dev.bicepparam").read_text()
    for old, new in [
        ("param environmentName = 'dev'", "param environmentName = 'prod'"),
        ("param ownerReference = 'REVIEW-ONLY-NO-OWNER-ASSIGNED'", "param ownerReference = ''"),
        ("param workloadName = 'nawa-dev-review'", "param workloadName = ''"),
        ("param runtimeDatabaseSecretVersion = '" + "0"*32 + "'", "param runtimeDatabaseSecretVersion = 'short'"),
        ("param apiImage = 'reviewonly.azurecr.io/nawa-api@sha256:" + "0"*64 + "'", "param apiImage = 'nginx:latest'"),
        ("param webOrigin = 'https://nawa.example.invalid'", "param webOrigin = ''"),
    ]:
        require(old in source, "Negative parameter fixture drifted")
        path = INFRA / "parameters" / (".invalid-" + uuid4().hex + ".bicepparam")
        path.write_text(source.replace(old, new))
        try:
            result = run("build-params", path, "--no-restore", "--outfile", args.output_directory / "invalid.parameters.json")
            require(result.returncode != 0 and "BCP" in result.stderr, "Compiler accepted invalid literal parameters")
            negative.append({"parameter": old.split()[1], "compiler_rejected": True})
        finally:
            path.unlink()
    checks["six_invalid_literal_parameters_rejected"] = len(negative) == 6
    report = {"classification": "local_nawa_azure_workload_compilation", "recorded_at": datetime.now(timezone.utc).isoformat(),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "nawa_source_revision": contract["source"]["revision"], "host": platform.system(),
              "python": platform.python_version(), "compiler_sha256": compiler_hash,
              "compiler_version": run("--version").stdout.strip(), "checks": checks,
              "parameter_checks": parameter_results, "negative_compiler_cases": negative,
              "compiled_canonical_sha256": canonical_hash(template), "leaf_definition_count": 7,
              "inputs_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(INFRA.rglob("*")) if p.is_file()},
              "azure_sign_in_performed": False, "provider_validate_performed": False, "what_if_performed": False,
              "migration_executed": False, "resources_deployed": False, "ready_to_deploy": False,
              "blockers": ["actual_owner_inventory_region_quota_and_policy_pending", "promoted_nawa_images_and_oidc_pending",
                           "existing_storage_registration_and_mount_permissions_unverified", "key_vault_rbac_secret_versions_and_access_unverified",
                           "migration_and_runtime_db_roles_tls_and_timeouts_unverified", "provider_plan_cost_review_and_explicit_authorization_pending"],
              "scope": "Standalone compiler/linter, parameter and emitted-template checks only. No Azure API, role enforcement, image pull, TLS, storage, migration or application acceptance."}
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return 2 if args.require_deployable else 0


if __name__ == "__main__":
    raise SystemExit(main())
