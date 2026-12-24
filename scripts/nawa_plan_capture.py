"""Capture a bounded Azure bootstrap preview; never deploy or grant approval."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from scripts.azure_preflight import (AzureCliReader, Blocked, ROOT, bounded_cli_stdout,
    evaluate, fingerprint, private_local_path, validate_target)
from scripts.nawa_plan_intake import bounded_bytes, checkout_context, decode, digest, parameters, review
from scripts.nawa_plan_roles import exact_bootstrap_ids
from scripts.verify_nawa_azure import INFRA, inspect_template

WHAT_IF_TIMEOUT = 180


def need(value, code):
    if not value:
        raise Blocked(code)


def write_private(path, raw):
    with path.open("xb") as output:
        output.write(raw)
    path.chmod(0o600)


def json_bytes(value):
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def compile_artifact(compiler, destination):
    manifest = json.loads((ROOT / "infra/azure/toolchain.json").read_text(encoding="utf-8"))
    expected = next(a["sha256"] for a in manifest["assets"] if a["name"] == "bicep-linux-x64")
    need(digest(compiler.read_bytes()) == expected, "pinned_linux_compiler_required")
    try:
        result = subprocess.run([str(compiler), "build", str(INFRA / "main.bicep"),
            "--no-restore", "--outfile", str(destination)], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        raise Blocked("compiler_execution_failed") from None
    need(result.returncode == 0, "compiler_execution_failed")
    destination.chmod(0o600)
    return bounded_bytes(destination), expected


def validate_artifacts(target, template_raw, parameters_raw):
    template = decode(template_raw)
    contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text(encoding="utf-8"))
    inspect_template(template, contract)
    values = parameters(template, decode(parameters_raw))
    need(values["enableApplication"] is False, "bootstrap_only")
    need(all(values[key] == target[field] for key, field in {
        "environmentName": "environment_name", "workloadName": "workload_name", "ownerReference": "owner_reference"}.items())
        and all(values[key] == target["bindings"][role] for key, role in {
            "environmentResourceName": "environment", "runtimeIdentityName": "runtime_identity",
            "registryName": "registry", "keyVaultName": "key_vault"}.items())
        and values["location"] in (target["expected_location"], "[resourceGroup().location]"),
        "target_matches_parameters")
    exact_bootstrap_ids(template, target, values)


def what_if_arguments(target, bundle, revision):
    validate_target(target, live=True)
    need(re.fullmatch("[a-f0-9]{40}", revision) is not None, "source_revision_shape")
    return ["deployment", "group", "what-if", "--subscription", target["subscription_id"],
        "--resource-group", target["resource_group"], "--name", "nawa-preview-" + revision[:12],
        "--template-file", str(bundle / "main.json"), "--parameters", "@" + str(bundle / "parameters.json"),
        "--mode", "Incremental", "--result-format", "ResourceIdOnly", "--validation-level", "ProviderNoRbac",
        "--no-pretty-print", "--no-prompt", "true", "--output", "json", "--only-show-errors"]


class CaptureTransport:
    def __init__(self, target, *, executable=None, mode="live"):
        self.metadata = AzureCliReader(target, executable=executable, mode=mode)
        self.mode = self.metadata.mode

    def what_if(self, target, bundle, revision):
        environment = {**os.environ, "AZURE_CORE_COLLECT_TELEMETRY": "no",
            "AZURE_EXTENSION_USE_DYNAMIC_INSTALL": "no", "AZURE_CORE_ONLY_SHOW_ERRORS": "true"}
        try:
            process = subprocess.Popen([self.metadata.executable, *what_if_arguments(target, bundle, revision)],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment,
                start_new_session=True, bufsize=0)
            return bounded_cli_stdout(process, timeout=WHAT_IF_TIMEOUT, response_limit=2*1024*1024)
        except OSError:
            raise Blocked("what_if_transport_unavailable") from None


def account_matches(target, account):
    return isinstance(account, dict) and all(isinstance(account.get(key), str) and
        account[key].lower() == target[field].lower() for key, field in
        (("id", "subscription_id"), ("tenantId", "tenant_id"))) and (
        account.get("state") == "Enabled" and account.get("environmentName") == "AzureCloud")


def capture_packet(target_raw, parameters_raw, bundle, compiler, *, context=checkout_context,
                   compile_template=compile_artifact, transport_factory=CaptureTransport):
    """Injectable boundaries exist for controlled tests; the CLI exposes no shim option."""
    target = decode(target_raw)
    validate_target(target, live=True)
    private_local_path(bundle)
    need(not bundle.exists(), "new_private_bundle_required")
    revision, inputs = context()
    need(re.fullmatch("[a-f0-9]{40}", revision) is not None, "source_revision_shape")
    # An exclusive directory owns all outputs. Failures retain a private partial packet.
    bundle.mkdir(mode=0o700)
    write_private(bundle / "target.json", target_raw)
    write_private(bundle / "parameters.json", parameters_raw)
    template_raw, compiler_hash = compile_template(compiler, bundle / "main.json")
    need(bounded_bytes(bundle / "main.json") == template_raw, "compiled_bytes_changed")
    validate_artifacts(target, template_raw, parameters_raw)
    need(context() == (revision, inputs), "source_changed_during_capture")
    transport = transport_factory(target)
    need(transport.mode in {"live", "controlled_cli_shim"}, "invalid_capture_transport")
    metadata = evaluate(target, transport.metadata)
    write_private(bundle / "preflight.json", json_bytes(metadata))
    need(metadata["metadata_conditions_met"], "metadata_preflight_blocked")
    # ProviderNoRbac and diagnostics require current CLI support, never a silent downgrade.
    version = transport.metadata.read("cli_version")
    need(isinstance(version, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
         and tuple(map(int, version.split("."))) >= (2, 76, 0), "azure_cli_276_required")
    need(account_matches(target, transport.metadata.read("account")), "capture_account_mismatch")
    def unchanged():
        need(context() == (revision, inputs), "source_changed_during_capture")
        need(bounded_bytes(bundle / "main.json") == template_raw and
             bounded_bytes(bundle / "parameters.json") == parameters_raw and
             bounded_bytes(bundle / "target.json") == target_raw, "packet_inputs_changed_during_capture")
    unchanged()
    started = datetime.now(timezone.utc)
    result_raw = transport.what_if(target, bundle, revision)
    decode(result_raw)  # Bounded/strict JSON; no raw provider errors enter stdout.
    need(account_matches(target, transport.metadata.read("account")), "capture_account_mismatch")
    unchanged()
    write_private(bundle / "what-if.json", result_raw)
    recorded = datetime.now(timezone.utc)
    capture = {"format_version": 1, "classification": "private_capture", "source_revision": revision,
        "source_inputs_sha256": inputs, "target_fingerprint": fingerprint(target),
        "template_sha256": digest(template_raw), "parameters_sha256": digest(parameters_raw),
        "what_if_sha256": digest(result_raw), "recorded_utc": recorded.isoformat(),
        "deployment_mode": "Incremental", "result_format": "ResourceIdOnly", "excluded_change_types": []}
    intake = review(target, template_raw, parameters_raw, capture, result_raw, revision, inputs,
                    mode="private_import", now=recorded)
    # Controlled packets are never consumable as independently captured live packets.
    if transport.mode != "live":
        capture["classification"] = "controlled_capture_not_live"
        intake["observation_mode"] = "controlled_cli_shim"
    write_private(bundle / "intake.json", json_bytes(intake))
    invocation = {"classification": "nawa_what_if_process_capture", "observation_mode": transport.mode,
        "source_revision": revision, "compiler_sha256": compiler_hash, "azure_cli_version": version,
        "started_utc": started.isoformat(), "recorded_utc": recorded.isoformat(),
        "validation_level": "ProviderNoRbac", "result_format": "ResourceIdOnly", "deployment_mode": "Incremental",
        "packet_written": True, "scope_conditions_met": intake["scope_conditions_met"],
        "live_mode_cli_process_completed": transport.mode == "live", "provider_origin_authenticated": False,
        "complete_provider_coverage_verified": False, "iam_properties_reviewed": False,
        "cloud_mutation_performed": False, "deployment_authorized": False, "ready_to_deploy": False}
    write_private(bundle / "invocation.json", json_bytes(invocation))
    write_private(bundle / "capture.json", json_bytes(capture))  # Completion marker is written last.
    return invocation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--parameters", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--new-bundle", type=Path, required=True)
    parser.add_argument("--require-deployable", action="store_true")
    args = parser.parse_args()
    try:
        need(sys.platform == "linux", "capture_requires_linux")
        for path in (args.target, args.parameters, args.new_bundle):
            private_local_path(path)
        result = capture_packet(bounded_bytes(args.target), bounded_bytes(args.parameters),
                                args.new_bundle.resolve(), args.compiler.resolve())
        print(json.dumps(result))
        return 0 if result["scope_conditions_met"] and not args.require_deployable else 2
    except (Blocked, OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        code = str(error) if isinstance(error, Blocked) and re.fullmatch("[a-z][a-z0-9_]{0,79}", str(error)) else "capture_input_or_execution_failed"
        print(json.dumps({"classification": "nawa_what_if_process_capture", "packet_written": False,
            "deployment_authorized": False, "ready_to_deploy": False, "blockers": [code]}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
