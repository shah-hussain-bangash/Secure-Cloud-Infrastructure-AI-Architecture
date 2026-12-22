"""Validate a review-only hosting contract; never query or change Azure."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def validate(value):
    checks = {}
    def require(name, condition):
        checks[name] = bool(condition)
        if not condition:
            raise ValueError("NAWA hosting contract failed: " + name)
    require("version_and_review_scope", type(value.get("format_version")) is int and value["format_version"] == 2
            and value.get("classification") == "review_only_nawa_container_apps_contract")
    source = value["source"]
    require("source_pin_and_ownership", source["repository"] == "shah-hussain-bangash/nawa-document-intelligence"
            and bool(re.fullmatch("[a-f0-9]{40}", source["revision"])) and source["business_logic_copied"] is False)
    require("source_file_pins", len(source["files"]) >= 9 and len({f["path"] for f in source["files"]}) == len(source["files"])
            and all(f["path"].startswith("portal/") and ".." not in f["path"].split("/")
                    and bool(re.fullmatch("[a-f0-9]{40}", f["git_blob_sha"])) for f in source["files"]))
    platform = value["platform"]
    require("regular_managed_single_replica", platform["cloud"] == "Azure" and platform["service"] == "Container Apps"
            and platform["variant"] == "regular" and platform["topology"] == "one_revision_three_containers_shared_network"
            and platform["replicas"] == {"min": 1, "max": 1})
    ingress = platform["ingress"]
    require("tls_web_only_ingress", ingress["container"] == "web" and ingress["target_port"] == 8080
            and ingress["tls_required"] is True and ingress["additional_exposed_ports"] == [])
    require("termination_budget", platform["termination_grace_seconds"] >= 30)
    env = value["shared_environment"]
    expected = {"APP_ENV": "production", "AUTH_MODE": "oidc", "SEED_DEMO": "false", "MODEL_MODE": "extractive",
                "RETRIEVAL_MODE": "lexical", "INLINE_INGESTION": "false", "DATA_DIR": "/app/.data",
                "OCR_MODE": "auto", "OCR_LANGUAGES": "eng+ara", "OCR_MAX_PAGES": "6", "NAWA_RECOVERY_QUARANTINE": "false"}
    require("bounded_model_disconnected_environment", env == expected)
    bindings = value["configuration_bindings"]
    require("configuration_key_allowlist", set(bindings) == {"DATABASE_URL", "OIDC_CLIENT_SECRET", "WEB_ORIGIN", "OIDC_ISSUER", "OIDC_CLIENT_ID", "OIDC_REDIRECT_URI"})
    require("secret_references_not_values", bindings["DATABASE_URL"] == {
        "kind": "secret_reference", "name": "nawa-database-url", "consumers": ["api", "worker"]}
        and bindings["OIDC_CLIENT_SECRET"] == {
        "kind": "secret_reference", "name": "nawa-oidc-client-secret", "consumers": ["api"]})
    require("same_origin_oidc_contract", bindings["WEB_ORIGIN"]["kind"] == "https_origin"
            and bindings["OIDC_ISSUER"]["kind"] == "https_issuer"
            and bindings["OIDC_REDIRECT_URI"]["path"] == "/auth/callback")
    containers = value["containers"]
    require("three_distinct_roles", len(containers) == 3 and {c["name"] for c in containers} == {"api", "web", "worker"})
    roles = {c["name"]: c for c in containers}
    require("separate_start_commands", roles["api"]["command"] == [
        "python", "-m", "uvicorn", "uae_ai.main:app", "--host", "0.0.0.0", "--port", "8000"]
        and roles["web"]["command"] == ["nginx", "-g", "daemon off;"]
        and roles["worker"]["command"] == ["python", "/opt/nawa-worker-supervisor.py"])
    require("no_role_environment_downgrade", "environment" not in roles["api"] and "environment" not in roles["web"])
    for name, container in roles.items():
        require(name + "_port_and_probe_contract",
                container["port"] == {"api": 8000, "web": 8080, "worker": 8001}[name]
                and {p["type"] for p in container["probes"]} == {"Startup", "Liveness", "Readiness"}
                and len(container["probes"]) == 3
                and all(set(p) == ({"type", "path", "port", "period_seconds", "failure_threshold"} |
                                     ({"initial_delay_seconds"} if p["type"] == "Startup" else set()))
                        and p["port"] == container["port"] and p["path"] ==
                        ("/health/live" if p["type"] == "Liveness" else "/health/ready")
                        and 1 <= p["period_seconds"] <= 240 and 1 <= p["failure_threshold"] <= 10
                        and (1 <= p["initial_delay_seconds"] <= 60 if p["type"] == "Startup"
                             else p["period_seconds"] == 10 and p["failure_threshold"] >= 3)
                        for p in container["probes"]))
        require(name + "_bounded_resources", 0 < container["resources"]["cpu"] <= 1
                and container["resources"]["memory_gib"] == container["resources"]["cpu"] * 2)
        image = container["image"]
        require(name + "_immutable_image_or_explicit_pending", image is None or
                bool(re.fullmatch(r"[a-z0-9][a-z0-9./_-]+@sha256:[a-f0-9]{64}", image)))
    require("worker_heartbeat_and_startup_window", roles["worker"]["heartbeat_max_age_seconds"] == 300
            and roles["worker"]["environment"] == {"WORKER_HEARTBEAT_FILE": "/tmp/nawa-worker-heartbeat"}
            and all(next(p for p in roles[name]["probes"] if p["type"] == "Startup")["initial_delay_seconds"]
                    + (next(p for p in roles[name]["probes"] if p["type"] == "Startup")["failure_threshold"] - 1)
                    * next(p for p in roles[name]["probes"] if p["type"] == "Startup")["period_seconds"]
                    >= (320 if name == "worker" else 300) for name in roles))
    require("least_storage_exposure", roles["api"]["evidence_mount"] == "read_write"
            and roles["worker"]["evidence_mount"] == "read_write" and roles["web"]["evidence_mount"] == "none")
    data = value["data"]
    require("durable_data_and_verified_db_tls_contract", data["database"]["engine"] == "PostgreSQL"
            and data["database"]["tls_verification_required"] is True
            and data["evidence"]["mount_path"] == "/app/.data"
            and data["evidence"]["durability"] == "shared_persistent_filesystem_required")
    require("quarantined_recovery_contract", data["recovery"]["restore_quarantine_required"] is True
            and data["recovery"]["access_reconciliation_required_before_reopening"] is True)
    require("explicit_separate_migration", value["migration"]["command"] == ["python", "-m", "alembic", "upgrade", "head"]
            and value["migration"]["separate_from_runtime"] is True
            and value["migration"]["expected_schema"] == "c12500000004")
    # This milestone never accepts a contract as deployment authorization.
    require("no_deployment_authorization", value["deployment_gates"]["deployment_authorized"] is False
            and ingress["public_exposure_approved"] is False)
    blockers = ["deployment_authorization_pending", "actual_nawa_image_integration_not_replayed"]
    blockers += ["image_promotion_pending:" + c["name"] for c in containers if c["image"] is None]
    blockers += ["configuration_pending:" + name for name in ("WEB_ORIGIN", "OIDC_ISSUER", "OIDC_CLIENT_ID", "OIDC_REDIRECT_URI")
                 if bindings[name].get("approved_value") is None]
    blockers += ["deployment_gate_pending:" + key for key, val in value["deployment_gates"].items()
                 if not val and key != "deployment_authorized"]
    return {"classification": "nawa_hosting_contract_validation", "checks": checks,
            "structurally_valid": True, "ready_to_deploy": False, "blockers": blockers,
            "source_revision": source["revision"],
            "scope": "Local structural contract checks only. Source pins were inspected separately; no private source retrieval, image integration, Azure provider validation, identity or storage acceptance is performed."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, default=ROOT / "workloads/nawa/contract.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--require-deployable", action="store_true")
    args = parser.parse_args()
    try:
        report = validate(json.loads(args.contract.read_text()))
    except (KeyError, TypeError, ValueError):
        raise SystemExit("Invalid NAWA hosting contract; review the required boundaries") from None
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return 2 if args.require_deployable else 0


if __name__ == "__main__":
    raise SystemExit(main())
