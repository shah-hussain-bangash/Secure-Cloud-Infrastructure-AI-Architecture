"""Run reviewed private NAWA identity tests natively; publish sanitized metadata only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from time import monotonic
from uuid import uuid4
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
METADATA = r"""
import importlib.metadata as metadata,json,os,platform,re,sqlite3,sys,tomllib
from pathlib import Path
from packaging.requirements import Requirement
assert sys.version_info[:2]==(3,12), 'Python 3.12 required'
root=Path(sys.argv[1])
text=(root/'requirements-dev.lock').read_text(encoding='utf-8')
logical=re.sub(r'\\\s*\n', ' ', text)
expected={}
for line in logical.splitlines():
    if not line.strip() or line.lstrip().startswith('#'): continue
    hashes=re.findall(r'--hash=sha256:[a-f0-9]{64}',line)
    assert hashes, 'unhashed requirement'
    item=Requirement(re.sub(r'\s+--hash=sha256:[a-f0-9]{64}','',line).strip())
    if item.marker and not item.marker.evaluate(): continue
    pins=list(item.specifier)
    assert len(pins)==1 and pins[0].operator=='==', 'unpinned requirement'
    name=re.sub(r'[-_.]+','-',item.name).lower()
    assert name not in expected or expected[name]==pins[0].version, 'conflicting marker selection'
    expected[name]=pins[0].version
installed={re.sub(r'[-_.]+','-',d.metadata['Name']).lower():d.version for d in metadata.distributions()}
assert installed==expected, 'installed metadata differs from platform lock projection'
assert installed['pyjwt']=='2.15.1' and installed['pytest']=='8.4.2'
print(json.dumps({'python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,'logical_cpus':os.cpu_count(),
                  'host_system':platform.system(),'host_platform':platform.platform(),
                  'native_process_limits':'not_configured','locked_distribution_count':len(expected),'pyjwt':installed['pyjwt'],'pytest':installed['pytest'],
                  'fastapi':installed['fastapi'],'sqlalchemy':installed['sqlalchemy'],
                  'platform_lock_versions_match':True}))
"""


def need(value, message):
    if not value:
        raise RuntimeError(message)


def validate_selection(plan, deployment, revision, parent, changes, blobs, dirty):
    source = plan["source"]
    need(plan["format_version"] == 1 and plan["classification"] == "private_oidc_fixture_acceptance_contract", "wrong_identity_contract")
    need(source["repository"] == deployment["source"]["repository"]
         and source["application_revision"] == deployment["source"]["revision"], "identity_application_pin_mismatch")
    need(re.fullmatch("[a-f0-9]{40}", source["test_revision"]) is not None
         and revision == source["test_revision"] and parent == source["application_revision"]
         and revision != parent and not dirty, "identity_test_revision_or_cleanliness_mismatch")
    path = source["added_test_path"]
    need(path.startswith("portal/tests/integration/") and path.endswith(".py") and ".." not in path.split("/"),
         "identity_test_path_not_allowed")
    need(changes == ["A\t" + path], "identity_candidate_must_only_add_reviewed_test")
    expected = {item["path"]: item["git_blob_sha"] for item in deployment["source"]["files"]}
    expected[path] = source["test_git_blob_sha"]
    need(blobs == expected, "identity_reviewed_file_blob_mismatch")
    need(type(plan["expected_tests"]) is int and 0 < plan["expected_tests"] <= 50
         and plan["selectors"] and all(re.fullmatch(r"tests/integration/[a-z0-9_]+\.py(?:::[a-z0-9_]+)?", s)
                                      for s in plan["selectors"]), "identity_test_selection_not_allowed")
    need(plan["database"] == "disposable_sqlite" and plan["provider"] == "in_process_httpx_fixture"
         and plan["deployment_authorized"] is False and plan["python_minor"] == "3.12"
         and plan["network_identity_verified"] is False and plan["tls_handshake_verified"] is False,
         "identity_fixture_scope_mismatch")
    return True


def child_environment(directory, original):
    path = Path(directory)
    allowed = ("PATH", "SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS",
               "PROCESSOR_ARCHITECTURE", "LANG", "LC_ALL", "TZ")
    env = {key: original[key] for key in allowed if key in original}
    for name in ("tmp", "home", "appdata"):
        (path / name).mkdir(parents=True, exist_ok=True)
    env.update(TEMP=str(path / "tmp"), TMP=str(path / "tmp"), TMPDIR=str(path / "tmp"),
               HOME=str(path / "home"), USERPROFILE=str(path / "home"),
               LOCALAPPDATA=str(path / "appdata"), APPDATA=str(path / "appdata"),
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
               APP_ENV="test", AUTH_MODE="demo", SEED_DEMO="false", MODEL_MODE="extractive",
               RETRIEVAL_MODE="lexical", NAWA_RECOVERY_QUARANTINE="false",
               DATABASE_URL="sqlite:///" + (path / "import-only.db").as_posix(),
               DATA_DIR=str(path / "import-only-data"))
    return env


def summarize_junit(path, expected):
    cases = ET.parse(path).getroot().findall(".//testcase")
    need(len(cases) == expected, "identity_test_count_mismatch")
    need(all(not any(case.find(tag) is not None for tag in ("failure", "error", "skipped")) for case in cases),
         "identity_tests_failed_or_skipped")
    return [{"name": case.attrib["name"], "seconds": float(case.attrib.get("time", 0))} for case in cases]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True, help="Dedicated Python 3.12 environment installed from the hash-required development lock")
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists(), "use_new_output_path")
    source, interpreter = args.source.resolve(), args.python.resolve()
    need(interpreter.is_file(), "identity_python_missing")
    plan = json.loads((ROOT / "workloads/nawa/identity-acceptance.json").read_text())
    deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(source), *arguments], text=True, encoding="utf-8", timeout=30).strip()
    blobs = {}
    for path in [item["path"] for item in deployment["source"]["files"]] + [plan["source"]["added_test_path"]]:
        row = git("ls-tree", "HEAD", "--", path)
        need(row, "identity_private_file_missing")
        blobs[path] = row.split()[2]
    # Preserve the leading A<TAB> in the name-status row; no source content is copied.
    validate_selection(plan, deployment, git("rev-parse", "HEAD"), git("rev-parse", "HEAD^"),
                       git("diff", "--name-status", "HEAD^", "HEAD").splitlines(), blobs,
                       git("status", "--porcelain", "--untracked-files=normal"))
    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    private = scratch / ("nawa-identity-" + uuid4().hex)
    private.mkdir(mode=0o700)
    if os.name == "nt":
        owner = subprocess.check_output(["whoami"], text=True).strip()
        subprocess.run(["icacls", str(private), "/inheritance:r", "/grant:r", owner + ":(OI)(CI)F"],
                       capture_output=True, check=True)
    volatile = private / "volatile"
    volatile.mkdir()
    need(volatile.resolve().is_relative_to(private.resolve()) and private.resolve().is_relative_to(scratch),
         "identity_cleanup_path_escaped_scratch")
    env = child_environment(volatile, os.environ)
    sequence = 0
    def command(arguments, *, cwd=None, environment=env, timeout=180):
        nonlocal sequence
        sequence += 1
        result = subprocess.run(list(map(str, arguments)), cwd=cwd, env=environment, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=timeout)
        (private / ("operation-" + str(sequence) + ".log")).write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
        need(result.returncode == 0, "private_identity_operation_failed_" + str(sequence))
        return result.stdout.strip()
    report = {"classification": "actual_private_source_controlled_oidc_lifecycle",
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "application_revision": plan["source"]["application_revision"], "test_revision": plan["source"]["test_revision"],
              "test_pr": plan["source"]["test_pr"], "source_file_blobs": blobs, "checks": {"exact_clean_test_only_source": True},
              "private_source_copied_to_infrastructure": False, "docker_used": False,
              "external_identity_provider_verified": False, "tls_handshake_verified": False,
              "postgresql_concurrency_verified": False, "deployment_authorized": False, "passed": False}
    started = monotonic()
    try:
        report["environment"] = json.loads(command([interpreter, "-I", "-B", "-c", METADATA, source / "portal"]))
        command(["uv", "--no-config", "--offline", "pip", "check", "--python", interpreter])
        report["checks"]["installed_platform_lock_and_dependency_edges_match"] = True
        junit = private / "junit.xml"
        pytest_output = command([interpreter, "-I", "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "--basetemp", volatile / "pytest",
                 "--junitxml", junit, *plan["selectors"]], cwd=source / "portal")
        warning = re.search(r"(\d+) warnings?", pytest_output)
        report["pytest_warning_count"] = int(warning[1]) if warning else 0
        report["tests"] = summarize_junit(junit, plan["expected_tests"])
        report["junit_sha256"] = hashlib.sha256(junit.read_bytes()).hexdigest()
        report["checks"]["all_selected_tests_pass_without_skips"] = True
        report["checks"]["private_checkout_remains_clean"] = not git("status", "--porcelain", "--untracked-files=normal")
    finally:
        need(volatile.resolve().is_relative_to(private.resolve()) and private.resolve().is_relative_to(scratch),
             "identity_cleanup_path_escaped_scratch")
        shutil.rmtree(volatile)
        report["checks"]["temporary_application_data_removed"] = not volatile.exists()
        report["passed"] = "tests" in report and all(report["checks"].values())
        report["elapsed_seconds"] = round(monotonic() - started, 3)
        report["limitations"] = [
            "Actual source routes and production-settings cookie branch use an in-process HTTPS-origin TestClient/HTTPX provider fixture, disposable SQLite and ephemeral keys; no real IdP, TLS handshake or browser behavior is established.",
            "Expiry is driven through stored timestamps; logout-before-callback ordering is sequential, not concurrent PostgreSQL/cluster or provider-delivery acceptance.",
            "Existing user deactivation blocks access while inactive; reactivation, enterprise provisioning and secret/key rotation acceptance are outside this run.",
            "Dedicated hash-required dependency installation precedes this run; installed metadata/lock versions and dependency edges are checked, not installed file contents or signed provenance.",
            "Raw diagnostics/JUnit remain in private ignored scratch; temporary databases/provider state are removed. New lifecycle tests disable external HTTP transports; no OS network sandbox or native process resource limit is claimed.",
            "Private hosted CI, complete application suite, container integration, cloud and model-quality acceptance remain separate gates."]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report), flush=True)
    need(report["passed"], "private_identity_acceptance_failed")


if __name__ == "__main__":
    main()
