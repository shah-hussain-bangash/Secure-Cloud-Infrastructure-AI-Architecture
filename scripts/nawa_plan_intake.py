"""Offline bootstrap what-if scope intake. Never contacts Azure or grants approval."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
from uuid import UUID

from scripts.azure_preflight import Blocked, fingerprint, prefix, private_local_path, validate_target
from scripts.verify_nawa_azure import inspect_template, parameter_checks

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 2 * 1024 * 1024
MAX_CHANGES = 32
PENDING = ["provider_origin_and_coverage_not_authenticated", "iam_property_review_pending",
           "live_inventory_ownership_cost_and_release_gates_pending", "human_review_and_deployment_authorization_pending"]


def need(value, reason):
    if not value:
        raise Blocked(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    need(isinstance(raw, bytes) and len(raw) <= MAX_BYTES, "bounded_json_required")
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            need(key not in obj, "duplicate_json_key")
            obj[key] = value
        return obj
    def nonfinite(unused):
        raise Blocked("non_finite_json")
    try:
        result = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_constant=nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise Blocked("invalid_json") from None
    need(isinstance(result, dict), "json_object_required")
    return result


def bounded_bytes(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    need(len(raw) <= MAX_BYTES, "bounded_json_required")
    return raw


def source_inputs():
    paths = sorted((ROOT / "infra/azure/workloads/nawa").rglob("*.bicep"))
    paths += sorted((ROOT / "infra/azure/workloads/nawa/parameters").glob("*.bicepparam"))
    paths += [ROOT / "workloads/nawa/contract.json", ROOT / "infra/azure/toolchain.json"]
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in paths}


def checkout_context():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=10).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT, text=True, timeout=10)
    need(not dirty.strip(), "clean_source_required")
    return revision, source_inputs()


def parameters(template, document):
    need(set(document) <= {"$schema", "contentVersion", "parameters"} and isinstance(document.get("parameters"), dict),
         "invalid_parameter_document")
    values = {key: value["defaultValue"] for key, value in template["parameters"].items() if "defaultValue" in value}
    for key, item in document["parameters"].items():
        need(key in template["parameters"] and isinstance(item, dict) and set(item) == {"value"},
             "inline_parameter_values_required")
        values[key] = item["value"]
    need(set(values) == set(template["parameters"]), "parameters_incomplete")
    parameter_checks(values)
    return values


def scope_buckets(target, values):
    group = prefix(target)
    vault = group + "/providers/Microsoft.KeyVault/vaults/" + values["keyVaultName"] + "/secrets/"
    return {
        "migration_identity": (group + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/"
                               + values["workloadName"] + "-migration"),
        "migration_job": group + "/providers/Microsoft.App/jobs/" + values["workloadName"] + "-migrate",
        "runtime_database_role": vault + values["runtimeDatabaseSecretName"] + "/providers/Microsoft.Authorization/roleAssignments/",
        "runtime_oidc_role": vault + values["oidcSecretName"] + "/providers/Microsoft.Authorization/roleAssignments/",
        "migration_database_role": vault + values["migrationDatabaseSecretName"] + "/providers/Microsoft.Authorization/roleAssignments/",
        "migration_registry_role": (group + "/providers/Microsoft.ContainerRegistry/registries/" + values["registryName"]
                                    + "/providers/Microsoft.Authorization/roleAssignments/"),
    }


def change_rows(result):
    need(result.get("status") == "Succeeded" and result.get("error") is None, "provider_result_not_successful")
    if "properties" in result:
        need(set(result) <= {"status", "error", "properties"}, "unsupported_provider_envelope")
        body = result["properties"]
    else:
        need(set(result) <= {"status", "error", "changes", "diagnostics", "potentialChanges", "nextLink"},
             "unsupported_provider_envelope")
        body = {key: value for key, value in result.items() if key not in {"status", "error"}}
    need(isinstance(body, dict) and set(body) <= {"changes", "diagnostics", "potentialChanges", "nextLink"},
         "unsupported_provider_envelope")
    need(body.get("diagnostics") in (None, []) and body.get("potentialChanges") in (None, [])
         and body.get("nextLink") in (None, ""), "provider_coverage_unresolved")
    rows = body.get("changes")
    need(isinstance(rows, list) and 0 < len(rows) <= MAX_CHANGES, "bounded_nonempty_changes_required")
    return rows


def review(target, template_raw, parameters_raw, capture, result_raw, revision, inputs, *, mode, now=None):
    now = now or datetime.now(timezone.utc)
    report = {"classification": "nawa_bootstrap_what_if_scope_intake", "observation_mode": mode,
              "recorded_utc": now.isoformat(), "source_revision": revision, "checks": {},
              "scope_conditions_met": False, "provider_origin_authenticated": False,
              "complete_provider_coverage_verified": False, "iam_properties_reviewed": False,
              "cloud_mutation_performed": False, "provider_what_if_invoked": False,
              "what_if_review_approved": False, "deployment_authorized": False, "ready_to_deploy": False,
              "blockers": list(PENDING)}
    def check(name, value):
        report["checks"][name] = bool(value)
        need(value, name)
    try:
        need(mode in {"synthetic_fixture", "private_import"}, "invalid_intake_mode")
        validate_target(target, live=mode == "private_import")
        check("capture_schema", isinstance(capture, dict) and set(capture) == {
            "format_version", "classification", "source_revision", "source_inputs_sha256",
            "target_fingerprint", "template_sha256", "parameters_sha256", "what_if_sha256",
            "recorded_utc", "deployment_mode", "result_format", "excluded_change_types"})
        check("capture_scope", type(capture["format_version"]) is int and capture["format_version"] == 1
              and capture["classification"] == ("synthetic_capture" if mode == "synthetic_fixture" else "private_capture")
              and capture["deployment_mode"] == "Incremental" and capture["result_format"] == "ResourceIdOnly"
              and capture["excluded_change_types"] == [])
        recorded = datetime.fromisoformat(capture["recorded_utc"])
        check("capture_freshness", recorded.utcoffset() is not None and -30 <= (now-recorded).total_seconds() <= 3600)
        check("source_and_target_binding", capture["source_revision"] == revision
              and capture["source_inputs_sha256"] == inputs and capture["target_fingerprint"] == fingerprint(target))
        check("exact_artifact_bytes_bound", capture["template_sha256"] == digest(template_raw)
              and capture["parameters_sha256"] == digest(parameters_raw) and capture["what_if_sha256"] == digest(result_raw))
        template, document, result = decode(template_raw), decode(parameters_raw), decode(result_raw)
        contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        report["nawa_source_revision"] = contract["source"]["revision"]
        inspect_template(template, contract)
        values = parameters(template, document)
        check("bootstrap_only", values["enableApplication"] is False)
        check("target_matches_parameters", all(values[key] == target[field] for key, field in {
            "environmentName": "environment_name", "workloadName": "workload_name", "ownerReference": "owner_reference"}.items())
            and all(values[key] == target["bindings"][role] for key, role in {
                "environmentResourceName": "environment", "runtimeIdentityName": "runtime_identity",
                "registryName": "registry", "keyVaultName": "key_vault"}.items())
            and values["location"] in (target["expected_location"], "[resourceGroup().location]"))
        buckets, counts, seen = scope_buckets(target, values), Counter(), set()
        rows = change_rows(result)
        for row in rows:
            need(isinstance(row, dict) and set(row) <= {"resourceId", "changeType", "before", "after", "delta",
                "unsupportedReason", "deploymentId", "symbolicName"}, "unsupported_change_row")
            need(all(row.get(key) in (None, [], {}) for key in ("before", "after", "delta", "unsupportedReason")),
                 "property_payload_or_unresolved_reason_present")
            need(row.get("changeType") == "Create", "non_create_or_unresolved_change")
            rid = row.get("resourceId")
            need(isinstance(rid, str) and len(rid) <= 1024 and chr(92) not in rid and not re.search(r"[%?#\s\[\]]", rid)
                 and all(part not in {"", ".", ".."} for part in rid.strip("/").split("/")), "invalid_resource_identifier")
            normalized = rid.lower()
            need(normalized not in seen, "duplicate_resource_identifier")
            seen.add(normalized)
            matches = []
            for label, expected in buckets.items():
                if label.endswith("_role"):
                    if normalized.startswith(expected.lower()):
                        suffix = rid[len(expected):]
                        try:
                            if str(UUID(suffix)) == suffix.lower(): matches.append(label)
                        except (ValueError, AttributeError):
                            pass
                elif normalized == expected.lower():
                    matches.append(label)
            need(len(matches) == 1, "unexpected_resource_scope")
            counts[matches[0]] += 1
        check("exact_bootstrap_scope_set", dict(counts) == {label: 1 for label in buckets})
        report.update(scope_conditions_met=True, change_counts=dict(sorted(counts.items())),
                      artifact_sha256={"template": digest(template_raw), "parameters": digest(parameters_raw),
                                       "what_if": digest(result_raw)}, target_fingerprint=fingerprint(target))
    except (Blocked, KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError) as error:
        report["blockers"].insert(0, str(error) if isinstance(error, Blocked) else "intake_shape_or_template_invalid")
    return report


def fixture(template_raw, parameters_raw, revision, inputs, now=None):
    now = now or datetime.now(timezone.utc)
    template, document = decode(template_raw), decode(parameters_raw)
    values = parameters(template, document)
    target = json.loads((ROOT / "infra/azure/workloads/nawa/preflight-target.example.json").read_text())
    target.update(workload_name=values["workloadName"], environment_name=values["environmentName"],
                  owner_reference=values["ownerReference"])
    target["bindings"] = {role: values[key] for role, key in {
        "environment": "environmentResourceName", "runtime_identity": "runtimeIdentityName",
        "registry": "registryName", "key_vault": "keyVaultName"}.items()}
    rows = [{"resourceId": scope + (f"00000000-0000-4000-8000-{index:012d}" if label.endswith("_role") else ""),
             "changeType": "Create"} for index, (label, scope) in enumerate(scope_buckets(target, values).items())]
    result_raw = (json.dumps({"status": "Succeeded", "properties": {"changes": rows}}, sort_keys=True) + "\n").encode()
    capture = {"format_version": 1, "classification": "synthetic_capture", "source_revision": revision,
               "source_inputs_sha256": inputs, "target_fingerprint": fingerprint(target),
               "template_sha256": digest(template_raw), "parameters_sha256": digest(parameters_raw),
               "what_if_sha256": digest(result_raw), "recorded_utc": now.isoformat(),
               "deployment_mode": "Incremental", "result_format": "ResourceIdOnly", "excluded_change_types": []}
    return target, capture, result_raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--fixture-compiled", type=Path)
    choice.add_argument("--private-bundle", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--require-deployable", action="store_true")
    args = parser.parse_args()
    try:
        need(not args.output.exists(), "new_output_required")
        revision, inputs = checkout_context()
        if args.fixture_compiled:
            template_raw = bounded_bytes(args.fixture_compiled / "main.json")
            parameters_raw = bounded_bytes(args.fixture_compiled / "dev.parameters.json")
            target, capture, result_raw = fixture(template_raw, parameters_raw, revision, inputs)
            mode = "synthetic_fixture"
        else:
            private_local_path(args.private_bundle)
            private_local_path(args.output)
            paths = {name: args.private_bundle / name for name in
                     ("target.json", "main.json", "parameters.json", "capture.json", "what-if.json")}
            for path in paths.values(): private_local_path(path)
            target, capture = decode(bounded_bytes(paths["target.json"])), decode(bounded_bytes(paths["capture.json"]))
            template_raw, parameters_raw, result_raw = (bounded_bytes(paths[name]) for name in ("main.json", "parameters.json", "what-if.json"))
            mode = "private_import"
        report = review(target, template_raw, parameters_raw, capture, result_raw, revision, inputs, mode=mode)
        report["host"] = platform.system()
        report["python"] = platform.python_version()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(report, output, indent=2)
        print(json.dumps(report))
        return 0 if report["scope_conditions_met"] and not args.require_deployable else 2
    except (Blocked, OSError, ValueError, KeyError, TypeError, RecursionError):
        print(json.dumps({"classification": "nawa_bootstrap_what_if_scope_intake", "scope_conditions_met": False,
                          "ready_to_deploy": False, "deployment_authorized": False, "blockers": ["invalid_or_unavailable_intake_input"]}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
