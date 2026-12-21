"""Compile and inspect Azure foundation locally; never invokes Azure APIs or deployment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
INFRA = ROOT / "infra/azure"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def walk(template):
    resources = template.get("resources", [])
    for resource in resources.values() if isinstance(resources, dict) else resources:
        if resource["type"] == "Microsoft.Resources/deployments":
            yield from walk(resource["properties"]["template"])
        else:
            yield resource


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--write-review", action="store_true")
    args = parser.parse_args()
    compiler = args.compiler.resolve()
    toolchain = json.loads((INFRA / "toolchain.json").read_text())
    actual_hash = hashlib.sha256(compiler.read_bytes()).hexdigest()
    require(actual_hash in {a["sha256"] for a in toolchain["assets"]}, "Compiler differs from recorded release asset")
    def run(*arguments):
        return subprocess.run([str(compiler), *map(str, arguments)], capture_output=True, text=True, timeout=90)
    version = run("--version")
    require(version.returncode == 0 and "version 0.50.24 " in version.stdout, "Unexpected compiler version")
    args.output_directory.mkdir(parents=True, exist_ok=True)
    compiled = args.output_directory / "main.json"
    build = run("build", INFRA / "main.bicep", "--no-restore", "--outfile", compiled)
    require(build.returncode == 0 and not build.stderr.strip(), "Foundation compilation/lint reported diagnostics: " + build.stderr)
    template = json.loads(compiled.read_text(encoding="utf-8-sig"))
    second = args.output_directory / "repeat.json"
    repeat = run("build", INFRA / "main.bicep", "--no-restore", "--outfile", second)
    require(repeat.returncode == 0 and not repeat.stderr.strip(), "Repeated compilation failed")
    checks = {"compile_and_lint_without_diagnostics": True,
              "repeated_compilation_equal": json.loads(second.read_text(encoding="utf-8-sig")) == template}
    for name in ("dev", "test"):
        result = run("build-params", INFRA / ("parameters/" + name + ".bicepparam"), "--no-restore",
                     "--outfile", args.output_directory / (name + ".parameters.json"))
        checks[name + "_parameters_compile"] = result.returncode == 0 and not result.stderr.strip()
    resources = list(walk(template))
    by_type = {r["type"]: r for r in resources}
    expected_types = {"Microsoft.ContainerRegistry/registries", "Microsoft.ManagedIdentity/userAssignedIdentities",
        "Microsoft.Authorization/roleAssignments", "Microsoft.OperationalInsights/workspaces",
        "Microsoft.App/managedEnvironments", "Microsoft.Insights/diagnosticSettings"}
    checks["exact_six_foundation_resource_types"] = len(resources) == 6 and set(by_type) == expected_types
    registry = by_type["Microsoft.ContainerRegistry/registries"]
    checks["registry_admin_and_anonymous_disabled"] = registry["properties"]["adminUserEnabled"] is False and registry["properties"]["anonymousPullEnabled"] is False
    checks["classic_registry_rbac_explicit"] = registry["properties"]["roleAssignmentMode"] == "LegacyRegistryPermissions"
    assignment = by_type["Microsoft.Authorization/roleAssignments"]
    checks["registry_scoped_service_principal_role"] = assignment["properties"]["principalType"] == "ServicePrincipal" and "Microsoft.ContainerRegistry/registries" in assignment["scope"]
    checks["only_acrpull_role_declared"] = "7f951dda-4ed3-4680-a7ca-43fe172d538d" in json.dumps(template)
    environment = by_type["Microsoft.App/managedEnvironments"]
    workspace = by_type["Microsoft.OperationalInsights/workspaces"]
    diagnostics = by_type["Microsoft.Insights/diagnosticSettings"]
    checks["azure_monitor_without_workspace_shared_key"] = environment["properties"]["appLogsConfiguration"]["destination"] == "azure-monitor" and workspace["properties"]["features"]["disableLocalAuth"] is True and "listKeys" not in json.dumps(template)
    checks["console_and_system_diagnostics_declared"] = {r["category"] for r in diagnostics["properties"]["logs"] if r["enabled"]} == {"ContainerAppConsoleLogs", "ContainerAppSystemLogs"}
    checks["no_workload_or_database_in_foundation"] = not any(r["type"] in {"Microsoft.App/containerApps", "Microsoft.DBforPostgreSQL/flexibleServers"} for r in resources) and template["outputs"]["workloadDeploymentIncluded"]["value"] is False
    checks["dev_test_only"] = template["parameters"]["environmentName"]["allowedValues"] == ["dev", "test"]
    checks["bounded_logging_parameters"] = template["parameters"]["logRetentionDays"]["allowedValues"] == [30, 60, 90] and template["parameters"]["logDailyQuotaGb"]["minValue"] == 1 and template["parameters"]["logDailyQuotaGb"]["maxValue"] == 5
    checks["no_secret_parameters_or_outputs"] = all(p["type"] not in {"secureString", "secureObject"} for p in template.get("parameters", {}).values()) and set(template["outputs"]) == {"registryId", "registryLoginServer", "runtimeIdentityId", "environmentId", "workspaceId", "workloadDeploymentIncluded"}
    negative = []
    for parameter, value in [("environmentName", "'prod'"), ("logRetentionDays", "7"), ("logDailyQuotaGb", "0"), ("logDailyQuotaGb", "6"), ("ownerReference", "''")]:
        fixture = INFRA / "parameters" / (".invalid-" + uuid4().hex + ".bicepparam")
        values = {"environmentName": "'dev'", "ownerReference": "'LOCAL-COMPILE-ONLY'", "logRetentionDays": "30", "logDailyQuotaGb": "1"}
        values[parameter] = value
        fixture.write_text("using '../main.bicep'\n" + "\n".join("param " + key + " = " + item for key, item in values.items()) + "\n", encoding="utf-8")
        try:
            result = run("build-params", fixture, "--no-restore", "--outfile", args.output_directory / "invalid.parameters.json")
            codes = sorted(set(re.findall(r"BCP[0-9]{3}", result.stderr)))
            rejected = result.returncode != 0 and bool(codes)
            negative.append({"parameter": parameter, "generated_value": value, "compiler_rejected": rejected, "diagnostic_codes": codes})
        finally:
            fixture.unlink()
    checks["five_invalid_parameter_sets_rejected"] = all(r["compiler_rejected"] for r in negative)
    review = INFRA / "review/main.json"
    if args.write_review:
        review.parent.mkdir(parents=True, exist_ok=True)
        review.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8", newline="\n")
    checks["review_arm_matches_compilation"] = review.is_file() and json.loads(review.read_text()) == template
    source_paths = [p for p in INFRA.rglob("*") if p.is_file() and p.suffix in {".bicep", ".bicepparam", ".json"}]
    report = {"classification": "local_azure_iac_static_validation", "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "compiler": version.stdout.strip(), "compiler_sha256": actual_hash, "host": platform.system(),
              "checks": checks, "negative_parameter_checks": negative, "leaf_resource_count": len(resources),
              "compiled_template_sha256": canonical_hash(template),
              "sources": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source_paths)},
              "azure_sign_in_performed": False, "azure_api_validation_performed": False,
              "what_if_performed": False, "resources_deployed": False, "production_ready": False,
              "limits": "Compiler/linter and static emitted-template checks only. No real role, registry, networking, logging, regional availability, cost, name availability or resource drift was tested."}
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"checks": checks, "negative_parameters": negative, "resources_deployed": False}))
    require(all(checks.values()), "One or more local IaC checks failed")


if __name__ == "__main__":
    main()
