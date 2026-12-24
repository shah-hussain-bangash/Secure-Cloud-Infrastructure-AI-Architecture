"""Explicitly scoped Azure metadata preflight. No deployment or secret operations."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import signal
import subprocess
import time
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
MAX_RESOURCES = 200
MAX_RESPONSE = 2 * 1024 * 1024
TYPES = {"environment": "Microsoft.App/managedEnvironments",
         "runtime_identity": "Microsoft.ManagedIdentity/userAssignedIdentities",
         "registry": "Microsoft.ContainerRegistry/registries", "key_vault": "Microsoft.KeyVault/vaults"}
API = {"runtime_identity": "2023-01-31", "registry": "2025-11-01", "key_vault": "2024-11-01"}
UNASSESSED = [
    "human_ownership_and_change_review_pending", "effective_roles_groups_pim_and_deny_assignments_not_assessed",
    "secret_versions_and_data_plane_access_not_read", "environment_storage_registration_and_permissions_not_read",
    "images_oidc_network_tls_and_database_acceptance_pending", "provider_validation_what_if_cost_and_authorization_pending",
    "os_release_and_independent_acceptance_pending"]


class Blocked(ValueError):
    pass


def need(condition, code):
    if not condition:
        raise Blocked(code)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def valid_uuid(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value.lower()
    except (ValueError, AttributeError):
        return False


def validate_target(target, live=False):
    expected = {"format_version", "classification", "tenant_id", "subscription_id", "resource_group", "owner_reference",
                "environment_name", "expected_location", "workload_name", "bindings"}
    need(isinstance(target, dict) and set(target) == expected, "invalid_target_schema")
    need(type(target["format_version"]) is int and target["format_version"] == 1, "invalid_target_schema")
    need(target["classification"] in {"synthetic_example", "private_live_target"}, "invalid_target_classification")
    need(all(valid_uuid(target[key]) for key in ("tenant_id", "subscription_id")), "invalid_target_identifier")
    need(target["environment_name"] in {"dev", "test"}, "non_reference_environment")
    need(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,62}", target["resource_group"])), "invalid_resource_group")
    need(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}", target["owner_reference"])), "invalid_owner_reference")
    need(bool(re.fullmatch(r"[a-z0-9]{2,40}", target["expected_location"])), "invalid_region")
    need(bool(re.fullmatch(r"[a-z][a-z0-9-]{2,23}", target["workload_name"])), "invalid_workload_name")
    bindings = target["bindings"]
    need(isinstance(bindings, dict) and set(bindings) == set(TYPES), "invalid_resource_bindings")
    need(all(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{1,49}", name)
             for name in bindings.values()), "invalid_resource_bindings")
    need(bool(re.fullmatch("[a-z0-9]{5,50}", bindings["registry"])), "invalid_registry_name")
    need(bindings["runtime_identity"].lower() != (target["workload_name"] + "-migration").lower(), "identity_name_collision")
    if live:
        need(target["classification"] == "private_live_target"
             and target["owner_reference"] not in {"fixture-owner", "REVIEW-ONLY-NO-OWNER-ASSIGNED"}
             and all(UUID(target[key]).int != 0 for key in ("tenant_id", "subscription_id")), "example_is_not_a_live_target")
    return target


def prefix(target):
    return "/subscriptions/" + target["subscription_id"] + "/resourceGroups/" + target["resource_group"]


def resource_ids(target):
    return {role: prefix(target) + "/providers/" + resource_type + "/" + target["bindings"][role]
            for role, resource_type in TYPES.items()}


def request_plan(target):
    validate_target(target)
    tags = "{project:tags.project,environment:tags.environment,purpose:tags.purpose,ownerReference:tags.ownerReference}"
    ids = resource_ids(target)
    # Queries are constants; caller data only enters validated path components.
    commands = {
        "cli_version": ["version", "--query", '"azure-cli"'],
        "account": ["account", "show", "--subscription", target["subscription_id"], "--query",
                    "{id:id,tenantId:tenantId,state:state,environmentName:environmentName}"],
    }
    queries = {
        "resource_group": "{id:id,location:location,tags:" + tags + ",provisioningState:properties.provisioningState}",
        "inventory": "{value:value[:201].{id:id,name:name,type:type,location:location,tags:" + tags + "},nextLink:nextLink}",
        "runtime_identity": "{id:id,tenantId:properties.tenantId,principalId:properties.principalId}",
        "registry": "{id:id,loginServer:properties.loginServer,adminUserEnabled:properties.adminUserEnabled,anonymousPullEnabled:properties.anonymousPullEnabled,roleAssignmentMode:properties.roleAssignmentMode,publicNetworkAccess:properties.publicNetworkAccess}",
        "key_vault": "{id:id,tenantId:properties.tenantId,enableRbacAuthorization:properties.enableRbacAuthorization,enableSoftDelete:properties.enableSoftDelete,enablePurgeProtection:properties.enablePurgeProtection,publicNetworkAccess:properties.publicNetworkAccess}",
    }
    paths = {"resource_group": prefix(target) + "?api-version=2021-04-01",
             "inventory": prefix(target) + "/resources?api-version=2021-04-01",
             **{role: ids[role] + "?api-version=" + API[role] for role in API}}
    for label, path in paths.items():
        commands[label] = ["rest", "--method", "GET", "--url", "https://management.azure.com" + path,
                           "--subscription", target["subscription_id"], "--query", queries[label]]
    return {label: args + ["--output", "json", "--only-show-errors"] for label, args in commands.items()}


class FixtureReader:
    mode = "synthetic_fixture"
    def __init__(self, target, responses):
        self.target_fingerprint = fingerprint(target)
        self.responses = responses
        self.completed = []

    def read(self, label):
        need(label in self.responses, "fixture_response_missing")
        self.completed.append(label)
        return self.responses[label]


def bounded_cli_stdout(process, *, timeout, response_limit):
    """Bound accepted stdout in memory and stop only this start_new_session group."""
    deadline = time.monotonic() + timeout
    output = bytearray()
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                need(remaining > 0, "azure_cli_timeout")
                if not selector.select(remaining):
                    raise Blocked("azure_cli_timeout")
                # Read at most one byte beyond the policy limit, including across chunks.
                chunk = os.read(process.stdout.fileno(), min(65536, response_limit + 1 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
                need(len(output) <= response_limit, "azure_cli_response_limit")
        try:
            process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise Blocked("azure_cli_timeout") from None
        need(process.returncode == 0, "azure_cli_query_failed")
        return bytes(output)
    finally:
        # Also stop descendants that retained stdout after their parent exited.
        # The process group is created by this reader; no caller-supplied PID is accepted.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            raise Blocked("azure_cli_cleanup_timeout") from None
        finally:
            process.stdout.close()


class AzureCliReader:
    mode = "live"
    def __init__(self, target, *, executable=None, timeout=30, response_limit=MAX_RESPONSE, mode="live"):
        need(mode in {"live", "controlled_cli_shim"}, "invalid_execution_mode")
        validate_target(target, live=mode == "live")
        need(os.name == "posix", "live_collector_requires_linux")
        self.mode = mode
        self.target_fingerprint = fingerprint(target)
        self.commands = request_plan(target)
        self.executable = executable or shutil.which("az")
        need(bool(self.executable), "azure_cli_not_available")
        self.timeout = timeout
        self.response_limit = response_limit
        self.completed = []

    def read(self, label):
        need(label in self.commands, "operation_not_allowed")
        environment = {**os.environ, "AZURE_CORE_COLLECT_TELEMETRY": "no",
                       "AZURE_EXTENSION_USE_DYNAMIC_INSTALL": "no", "AZURE_CORE_ONLY_SHOW_ERRORS": "true"}
        # No shell, stdout file, raw error log, token or credential cache is read.
        try:
            process = subprocess.Popen([self.executable, *self.commands[label]], stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, env=environment, start_new_session=True, bufsize=0)
            raw = bounded_cli_stdout(process, timeout=self.timeout, response_limit=self.response_limit)
            result = json.loads(raw)
        except (OSError, UnicodeError, json.JSONDecodeError):
            raise Blocked("azure_cli_response_unavailable") from None
        self.completed.append(label)
        return result


def evaluate(target, reader):
    checks = {}
    report = {"classification": "bounded_azure_metadata_preflight", "observation_mode": reader.mode,
              "recorded_at": datetime.now(timezone.utc).isoformat(), "checks": checks,
              "ready_to_deploy": False, "provider_validate_performed": False, "what_if_performed": False,
              "secret_values_requested": False, "cloud_mutation_performed": False,
              "collector_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "target_metadata_fingerprint": fingerprint(target), "blockers": list(UNASSESSED)}
    def check(name, condition):
        checks[name] = bool(condition)
        need(condition, name)
    def read(label):
        result = reader.read(label)
        need(isinstance(result, dict), "metadata_response_shape")
        return result
    def tagged(item):
        tags = item.get("tags", {})
        return isinstance(tags, dict) and all(tags.get(k) == v for k, v in {
            "project": "SecureCloudAI", "environment": target["environment_name"],
            "purpose": "synthetic-reference", "ownerReference": target["owner_reference"]}.items())
    def same_id(value, expected):
        return isinstance(value, str) and value.lower().rstrip("/") == expected.lower().rstrip("/")
    try:
        validate_target(target, live=reader.mode == "live")
        check("reader_target_binding", reader.target_fingerprint == fingerprint(target))
        version = reader.read("cli_version")
        check("cli_version_shape", isinstance(version, str) and bool(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)))
        report["azure_cli_version"] = version if reader.mode == "live" else None
        account = read("account")
        check("explicit_tenant_and_subscription", same_id(account.get("id"), target["subscription_id"])
              and same_id(account.get("tenantId"), target["tenant_id"]))
        check("enabled_public_azure_context", account.get("state") == "Enabled" and account.get("environmentName") == "AzureCloud")
        group = read("resource_group")
        check("resource_group_id_bound", same_id(group.get("id"), prefix(target)))
        check("group_region_and_reference_tags", group.get("location") == target["expected_location"] and tagged(group)
              and group.get("provisioningState") == "Succeeded")
        inventory = read("inventory")
        check("inventory_not_paginated", inventory.get("nextLink") in (None, ""))
        rows = inventory.get("value")
        check("bounded_metadata_rows", isinstance(rows, list) and len(rows) <= MAX_RESOURCES)
        seen = set()
        for item in rows:
            need(isinstance(item, dict) and isinstance(item.get("id"), str), "inventory_row_shape")
            rid = item["id"]
            need(rid.lower().startswith(prefix(target).lower() + "/providers/") and "?" not in rid
                 and "%" not in rid and all(p not in {"", ".", ".."} for p in rid.strip("/").split("/")),
                 "inventory_outside_target_scope")
            need(rid.lower() not in seen, "inventory_duplicate_id")
            seen.add(rid.lower())
        checks["inventory_ids_scoped_and_unique"] = True
        expected = resource_ids(target)
        for role, rid in expected.items():
            matches = [row for row in rows if same_id(row["id"], rid)]
            check(role + "_metadata_present", len(matches) == 1)
            item = matches[0]
            check(role + "_type_region_and_tags", item.get("type", "").lower() == TYPES[role].lower()
                  and item.get("location") == target["expected_location"] and tagged(item))
        planned = {
            "application": prefix(target) + "/providers/Microsoft.App/containerApps/" + target["workload_name"],
            "migration_job": prefix(target) + "/providers/Microsoft.App/jobs/" + target["workload_name"] + "-migrate",
            "migration_identity": prefix(target) + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/" + target["workload_name"] + "-migration"}
        for role, rid in planned.items():
            check(role + "_create_only_name_available", not any(same_id(row["id"], rid) for row in rows))
        report["inventory_counts"] = {"total": len(rows), "required_bindings": 4, "other_existing": len(rows) - 4}
        report["other_existing_resources_require_review"] = len(rows) > 4
        identity = read("runtime_identity")
        check("runtime_identity_id_and_tenant", same_id(identity.get("id"), expected["runtime_identity"])
              and same_id(identity.get("tenantId"), target["tenant_id"]) and valid_uuid(identity.get("principalId")))
        registry = read("registry")
        check("registry_id_bound", same_id(registry.get("id"), expected["registry"]))
        check("registry_authentication_flags", registry.get("adminUserEnabled") is False
              and registry.get("anonymousPullEnabled") is False
              and registry.get("roleAssignmentMode") == "LegacyRegistryPermissions")
        check("registry_public_cloud_server_metadata", isinstance(registry.get("loginServer"), str)
              and bool(re.fullmatch(r"[a-z0-9-]+\.azurecr\.io", registry["loginServer"])))
        vault = read("key_vault")
        check("vault_id_and_tenant", same_id(vault.get("id"), expected["key_vault"])
              and same_id(vault.get("tenantId"), target["tenant_id"]))
        check("vault_rbac_and_deletion_flags", vault.get("enableRbacAuthorization") is True
              and vault.get("enableSoftDelete") is True and vault.get("enablePurgeProtection") is True)
        report["metadata_conditions_met"] = True
    except (Blocked, KeyError, TypeError, AttributeError):
        import sys
        error = sys.exc_info()[1]
        code = str(error) if isinstance(error, Blocked) else "metadata_response_shape"
        report["blockers"].insert(0, code)
        report["metadata_conditions_met"] = False
    report["completed_operation_labels"] = list(reader.completed)
    report["live_inventory_observed"] = reader.mode == "live" and "inventory" in reader.completed
    return report


def private_local_path(path):
    base = (ROOT / ".local").resolve()
    need(base.is_relative_to(ROOT.resolve()) and path.resolve().is_relative_to(base), "live_paths_must_be_ignored_local")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fixture", type=Path)
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--target", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    try:
        need(not args.output.exists(), "use_new_output_path")
        if args.fixture:
            need(args.target is None, "fixture_and_target_are_separate")
            bundle = json.loads(args.fixture.read_text())
            need(bundle.get("classification") == "synthetic_preflight_fixture", "invalid_fixture_classification")
            target = bundle["target"]
            report = evaluate(target, FixtureReader(target, bundle["responses"]))
        else:
            need(args.target is not None, "private_target_required")
            private_local_path(args.target)
            private_local_path(args.output)
            target = json.loads(args.target.read_text())
            validate_target(target, live=True)
            report = evaluate(target, AzureCliReader(target))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as output:
            json.dump(report, output, indent=2)
    except (Blocked, OSError, ValueError, KeyError, TypeError) as error:
        reason = str(error) if isinstance(error, Blocked) else "input_or_cli_unavailable"
        print(json.dumps({"classification": "bounded_azure_metadata_preflight", "metadata_conditions_met": False,
                          "ready_to_deploy": False, "blocked_reason": reason, "live_inventory_observed": False}))
        return 2
    print(json.dumps(report))
    return 0 if report["metadata_conditions_met"] and not args.require_ready else 2


if __name__ == "__main__":
    raise SystemExit(main())
