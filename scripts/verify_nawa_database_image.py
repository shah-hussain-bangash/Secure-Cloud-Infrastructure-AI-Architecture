"""Qualify a public PostgreSQL candidate with synthetic SQL recovery and exact-image scans."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
from time import monotonic
from uuid import uuid4
from scripts.nawa_runner import require_runner, scanner_owner_flags
from scripts.scan_nawa_images import TRIVY, archive_binding, assess, fresh
from scripts.verify_nawa_source_build import overlay_lineage
from scripts.verify_nawa_database_patch import validate_patch, package_versions, restore_database, need

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--build-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists(), "use_new_output_path")
    runner_preflight = require_runner(ROOT / ".local")
    inputs = json.loads((ROOT / "workloads/nawa/database-build-inputs.json").read_text())
    private = ROOT / ".local" / ("nawa-db-" + uuid4().hex)
    private.mkdir(parents=True, mode=0o700)
    project, password, sequence = "nawa-db-" + uuid4().hex[:12], secrets.token_hex(24), 0
    checks, started = {}, monotonic()
    report = {"classification": "public_postgres_image_candidate_and_synthetic_restore", "runner_preflight": runner_preflight,
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "checks": checks, "images": {}, "actual_private_nawa_workload_exercised": False,
              "deployment_authorized": False, "production_ready": False}
    env_file, model_file, archive = private / "credential.env", private / "compose.json", private / "image.tar"
    def command(arguments, *, input_text=None, timeout=600, require_success=True):
        nonlocal sequence
        sequence += 1
        result = subprocess.run(list(map(str, arguments)), input=input_text, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout)
        (private / ("operation-" + str(sequence) + ".log")).write_text(
            (result.stdout + "\n" + result.stderr).replace(password, "<redacted>"), encoding="utf-8")
        if require_success:
            need(result.returncode == 0, "private_database_operation_failed_" + str(sequence)
                 + ": " + result.stderr.replace(password, "<redacted>")[-1200:])
            return result.stdout.strip()
        return result.returncode
    def docker(*arguments, **kwargs):
        return command(["docker", *arguments], **kwargs)
    def compose(*arguments, **kwargs):
        return command(["docker", "compose", "-p", project, "--env-file", env_file, "-f", model_file, *arguments], **kwargs)
    def inspect(reference):
        return json.loads(docker("image", "inspect", reference))[0]
    def run(reference, code):
        return docker("run", "--rm", "--name", project + "-audit", "--label", "securecloud.local-project=" + project,
                      "--network", "none", "--read-only", "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID",
                      "--security-opt", "no-new-privileges:true", "--memory", "128m", "--cpus", "0.5",
                      "--pids-limit", "64", "--entrypoint", "/bin/sh", reference, "-ec", code)
    def audit(reference):
        need(run(reference, "gosu postgres id -u") == "70" and run(reference, "gosu postgres id -g") == "70",
             "helper_privilege_drop_failed")
        return {"local_manifest": run(reference, "find /usr/local -type f ! -path /usr/local/bin/gosu -exec sha256sum {} \\; | sort"),
                "packages": package_versions(run(reference, "apk info -v")),
                "postgres_version": run(reference, "postgres --version"), "gosu_version": run(reference, "gosu --version"),
                "gosu_sha256": run(reference, "sha256sum /usr/local/bin/gosu").split()[0]}
    model = {"services": {"db": {"image": inputs["postgres_image"], "pull_policy": "never", "network_mode": "none",
              "mem_limit": "512m", "cpus": .5, "pids_limit": 128, "restart": "no",
              "environment": {"POSTGRES_DB": "nawa", "POSTGRES_USER": "nawa", "POSTGRES_PASSWORD": "${POSTGRES_PASSWORD}"},
              "volumes": ["database:/var/lib/postgresql/data"],
              "healthcheck": {"test": ["CMD-SHELL", "pg_isready -U nawa -d nawa"], "interval": "2s", "timeout": "3s", "retries": 60}}},
             "volumes": {"database": {}}}
    try:
        docker("pull", "--platform", "linux/amd64", inputs["postgres_image"])
        before, after = inspect(inputs["postgres_image"]), inspect(args.image)
        need(after["Os"] == before["Os"] == "linux" and after["Architecture"] == before["Architecture"] == "amd64",
             "unexpected_database_image_platform")
        overlay_lineage(before["RootFS"]["Layers"], after["RootFS"]["Layers"])
        for key in ("User", "Cmd", "Entrypoint", "WorkingDir", "Env"):
            need(before["Config"].get(key) == after["Config"].get(key), "database_runtime_config_changed")
        report["candidate"] = validate_patch(audit(before["Id"]), audit(after["Id"]),
                                             json.loads(args.build_receipt.read_text()))
        checks["engine_entrypoint_and_unrelated_packages_unchanged"] = True
        checks["same_source_helper_and_privilege_drop_verified"] = True
        env_file.write_text("POSTGRES_PASSWORD=" + password + "\n", encoding="utf-8")
        env_file.chmod(0o600)
        model_file.write_text(json.dumps(model), encoding="utf-8")
        compose("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "120", timeout=180)
        identifier = compose("ps", "-q", "db")
        def sql(text, **kwargs):
            return docker("exec", "-i", identifier, "psql", "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1",
                          "-U", "nawa", "-d", "nawa", input_text=text, **kwargs)
        sql("CREATE TABLE generated_case(id BIGSERIAL PRIMARY KEY, request_key TEXT UNIQUE, payload JSONB NOT NULL);"
            "CREATE TABLE generated_audit(id BIGSERIAL PRIMARY KEY, case_id BIGINT REFERENCES generated_case(id), action TEXT);"
            "INSERT INTO generated_case(request_key,payload) VALUES ('english','{\"amount\":\"1250.50\",\"language\":\"en\"}'),"
            "('arabic','{\"amount\":\"1500.00\",\"language\":\"ar\"}');"
            "INSERT INTO generated_audit(case_id,action) SELECT id,'synthetic_review' FROM generated_case;"
            "BEGIN; INSERT INTO generated_case(request_key,payload) VALUES ('rolled_back','{}'); ROLLBACK;")
        checks["generated_transactional_fixture_created"] = sql("SELECT count(*) FROM generated_case") == "2"
        report["recovery"] = restore_database(docker, compose, model, model_file, project, identifier, private,
                                              application_services=(), target_image=after["Id"])
        identifier = compose("ps", "-q", "db")
        restored = json.loads(docker("container", "inspect", identifier))[0]
        need(restored["Image"] == after["Id"] and restored["HostConfig"]["NetworkMode"] == "none"
             and not restored["HostConfig"].get("PortBindings"), "restore_image_or_network_mismatch")
        checks["fresh_candidate_restore_matches_all_tables_and_sequences"] = True
        checks["no_network_or_published_database_port"] = True
        checks["postgres_server_uid_70"] = docker("exec", identifier, "sh", "-ec", "grep '^Uid:' /proc/1/status").split()[1:] == ["70"] * 4
        sql("CREATE ROLE reference_reader NOLOGIN; GRANT USAGE ON SCHEMA public TO reference_reader;"
            "GRANT SELECT ON generated_case,generated_audit TO reference_reader;")
        checks["reader_can_read_restored_rows"] = sql("SET ROLE reference_reader; SELECT count(*) FROM generated_case").endswith("2")
        checks["reader_cannot_write"] = sql("SET ROLE reference_reader; INSERT INTO generated_case(request_key,payload) VALUES ('denied','{}');",
                                          require_success=False) != 0
        sql("INSERT INTO generated_case(request_key,payload) VALUES ('after_restore','{\"verified\":true}') ON CONFLICT DO NOTHING;"
            "INSERT INTO generated_case(request_key,payload) VALUES ('after_restore','{\"verified\":true}') ON CONFLICT DO NOTHING;")
        checks["new_write_and_unique_receipt_after_restore"] = sql("SELECT count(*) FROM generated_case WHERE request_key='after_restore'") == "1"
        expected = sql("SELECT payload::text FROM generated_case WHERE request_key='after_restore'")
        compose("stop", "--timeout", "30", "db", timeout=60)
        state = json.loads(docker("container", "inspect", identifier))[0]["State"]
        checks["graceful_postgres_stop_zero"] = not state["Running"] and state["ExitCode"] == 0
        compose("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "120", timeout=180)
        checks["post_restart_data_verified"] = sql("SELECT payload::text FROM generated_case WHERE request_key='after_restore'") == expected
        cache = private / "cache"
        cache.mkdir()
        def scan(*arguments, mounts=(), offline=True):
            flags = ["run", "--rm", "--name", project + "-scanner", "--label", "securecloud.local-project=" + project,
                     "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                     "--memory", "2g", "--cpus", "2", "--pids-limit", "256", "--tmpfs", "/tmp:rw,noexec,nosuid,size=1g,mode=1777"]
            flags += scanner_owner_flags()
            if offline: flags += ["--network", "none"]
            for mount in mounts: flags += ["--mount", mount]
            return docker(*flags, TRIVY, *arguments)
        mount = lambda source, target, readonly=False: "type=bind,src=" + str(source) + ",dst=" + target + (",readonly" if readonly else "")
        docker("pull", TRIVY)
        need("Version: 0.77.0" in scan("--version"), "wrong_scanner_version")
        scan("image", "--download-db-only", "--cache-dir", "/cache", "--no-progress", mounts=[mount(cache, "/cache")], offline=False)
        database = json.loads((cache / "db/metadata.json").read_text())
        fresh(database["UpdatedAt"], datetime.now(timezone.utc), 48 * 3600)
        db_hash = hashlib.sha256((cache / "db/trivy.db").read_bytes()).hexdigest()
        report.update(advisory_database_sha256=db_hash, advisory_database=database, scanner_image=TRIVY)
        for role, item in (("baseline", before), ("candidate", after)):
            docker("image", "save", "--output", archive, item["Id"])
            binding = archive_binding(archive, item["Id"], item["RootFS"]["Layers"],
                                      report["infrastructure_revision"] if role == "candidate" else None,
                                      "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture" if role == "candidate" else None)
            output = private / role
            output.mkdir()
            scan("image", "--input", "/target.tar", "--scanners", "vuln", "--pkg-types", "os,library", "--list-all-pkgs",
                 "--format", "json", "--output", "/out/scan.json", "--cache-dir", "/cache", "--skip-db-update",
                 "--skip-java-db-update", "--offline-scan", "--ignorefile", "/dev/null", "--no-progress", "--timeout", "5m",
                 mounts=[mount(cache, "/cache"), mount(archive, "/target.tar", True), mount(output, "/out")])
            raw = (output / "scan.json").read_bytes()
            result = assess(json.loads(raw), database, binding["image_config_digest"], "db")
            result["blocking_findings"] = [f for f in result.pop("findings") if f["severity"] in ("HIGH", "CRITICAL", "UNKNOWN")]
            result.update(artifact_binding=binding, raw_scan_sha256=hashlib.sha256(raw).hexdigest())
            report["images"][role] = result
            archive.unlink()
        checks["same_unchanged_advisory_database"] = hashlib.sha256((cache / "db/trivy.db").read_bytes()).hexdigest() == db_hash
        checks["both_exact_image_scans_completed"] = len(report["images"]) == 2
        report["candidate_database_advisory_gate_passed"] = report["images"]["candidate"]["local_advisory_policy_passed"]
    finally:
        archive.unlink(missing_ok=True)
        (private / "database.dump").unlink(missing_ok=True)
        owned = docker("ps", "-aq", "--filter", "label=securecloud.local-project=" + project).split()
        for identifier in owned: docker("rm", "-f", identifier)
        if model_file.exists() and env_file.exists():
            compose("down", "--volumes", "--remove-orphans", timeout=180)
        env_file.unlink(missing_ok=True)
        checks["owned_containers_removed"] = not docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + project)
        checks["owned_volumes_removed"] = not docker("volume", "ls", "-q", "--filter", "label=com.docker.compose.project=" + project)
        checks["owned_clients_removed"] = not docker("ps", "-aq", "--filter", "label=securecloud.local-project=" + project)
        checks["private_backup_archive_and_credentials_removed"] = not archive.exists() and not (private / "database.dump").exists() and not env_file.exists()
        report["passed"] = bool(report.get("candidate_database_advisory_gate_passed")) and all(checks.values())
        report["elapsed_seconds"] = round(monotonic() - started, 3)
        report["environment"] = {"host_system": platform.system(), "host_python": platform.python_version(),
                                 "docker": docker("version", "--format", "{{.Server.Version}}"),
                                 "platform": platform.platform(), "visible_cpus": os.cpu_count(),
                                 "visible_memory_bytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") if platform.system() == "Linux" else None,
                                 "database_limits": {"cpu": 0.5, "memory_mib": 512, "pids": 128},
                                 "scanner_limits": {"cpu": 2, "memory_mib": 2048, "pids": 256}}
        report["limitations"] = ["Public PostgreSQL image and synthetic SQL fixtures only; private NAWA workload is not exercised.",
            "Quiesced logical backup and empty-volume restore are on one disposable host; no off-host durability, PITR or RPO/RTO.",
            "SQL SET ROLE checks are not network identity/OIDC acceptance; no database port is published.",
            "Unsigned artifact declarations are checked; builder identity/signatures are not authenticated.",
            "API/worker findings, web MEDIUM, identity/storage/cloud/cost and release approval remain pending."]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({key: value for key, value in report.items() if key != "images"}), flush=True)
        print(json.dumps({"advisory_counts": {role: item["severity_counts"] for role, item in report["images"].items()}}), flush=True)
    need(report["passed"], "database_candidate_acceptance_incomplete")


if __name__ == "__main__":
    main()
