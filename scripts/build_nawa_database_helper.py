"""Rebuild the existing gosu source with a pinned Go SDK; do not change installed host tools."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tarfile
from urllib.request import urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def safe_member(name):
    value = name.replace("\\", "/")
    parts = value.split("/")
    need(not value.startswith("/") and ":" not in value and ".." not in parts and parts[0] == "go",
         "unsafe_sdk_archive_path")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-directory", type=Path, required=True)
    args = parser.parse_args()
    work = args.new_directory.resolve()
    need(not work.exists(), "use_new_build_directory")
    lock = json.loads((ROOT / "workloads/nawa/database-build-inputs.json").read_text())
    system = platform.system()
    need(system in lock["go"]["archives"] and platform.machine().lower() in ("amd64", "x86_64"), "unsupported_build_host")
    work.mkdir(parents=True, mode=0o700)
    if system == "Windows":
        owner = subprocess.check_output(["whoami"], text=True).strip()
        subprocess.run(["icacls", str(work), "/inheritance:r", "/grant:r", owner + ":(OI)(CI)F"],
                       check=True, capture_output=True)
    archive = lock["go"]["archives"][system]
    package = work / archive["file"]
    with urlopen("https://dl.google.com/go/" + archive["file"], timeout=120) as response, package.open("xb") as target:
        count = 0
        while chunk := response.read(1024 * 1024):
            count += len(chunk)
            need(count <= 110 * 1024 * 1024, "sdk_archive_too_large")
            target.write(chunk)
    need(checksum(package) == archive["sha256"], "sdk_archive_hash_mismatch")
    if system == "Windows":
        with zipfile.ZipFile(package) as bundle:
            for item in bundle.infolist():
                name = safe_member(item.filename)
                need((item.external_attr >> 16) & 0o170000 != 0o120000, "sdk_symlink_not_allowed")
                bundle.extract(item, work)
    else:
        with tarfile.open(package) as bundle:
            for item in bundle.getmembers():
                safe_member(item.name)
                need(not item.issym() and not item.islnk(), "sdk_symlink_not_allowed")
            bundle.extractall(work, filter="data")
    source = work / "source"
    environment = dict(os.environ)
    environment.update(GOENV="off", GOTOOLCHAIN="local", GOOS="linux", GOARCH="amd64", CGO_ENABLED="0",
                       GOPROXY="https://proxy.golang.org", GOSUMDB="sum.golang.org",
                       GOPRIVATE="", GONOSUMDB="", GONOPROXY="", GOFLAGS="",
                       GOCACHE=str(work / "cache"), GOMODCACHE=str(work / "modules"), GOPATH=str(work / "gopath"))
    def command(arguments, cwd=None):
        completed = subprocess.run(list(map(str, arguments)), cwd=cwd, env=environment,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        need(completed.returncode == 0, "build_operation_failed: " + completed.stderr[-1500:])
        return completed.stdout.strip()
    command(["git", "init", source])
    command(["git", "-C", source, "config", "core.autocrlf", "false"])
    command(["git", "-C", source, "remote", "add", "origin", lock["gosu"]["repository"]])
    command(["git", "-C", source, "fetch", "--depth", "1", "origin", lock["gosu"]["revision"]])
    command(["git", "-C", source, "checkout", "--detach", "FETCH_HEAD"])
    need(command(["git", "-C", source, "rev-parse", "HEAD"]) == lock["gosu"]["revision"], "source_revision_mismatch")
    go = work / "go/bin" / ("go.exe" if system == "Windows" else "go")
    need(command([go, "version"]).startswith("go version " + lock["go"]["version"] + " "), "sdk_version_mismatch")
    command([go, "mod", "download"], source)
    command([go, "mod", "verify"], source)
    module_hashes = {name: checksum(source / name) for name in ("go.mod", "go.sum")}
    artifact = work / "artifact"
    artifact.mkdir()
    second = work / "repeat"
    second.mkdir()
    flags = ["build", "-mod=readonly", "-trimpath", "-buildvcs=false", "-ldflags=-w"]
    for output in (artifact / "gosu", second / "gosu"):
        command([go, *flags, "-o", output, "."], source)
    need(checksum(artifact / "gosu") == checksum(second / "gosu"), "repeat_build_mismatch")
    need(not command(["git", "-C", source, "status", "--porcelain"]), "upstream_source_changed")
    metadata = command([go, "version", "-m", artifact / "gosu"])
    need(lock["go"]["version"] in metadata and "CGO_ENABLED=0" in metadata, "wrong_binary_metadata")
    report = {"classification": "local_pinned_gosu_rebuild", "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": command(["git", "rev-parse", "HEAD"], ROOT),
              "source_revision": lock["gosu"]["revision"], "gosu_version": lock["gosu"]["version"],
              "go_version": lock["go"]["version"], "host_system": system,
              "sdk_archive_sha256": archive["sha256"], "module_file_sha256": module_hashes,
              "artifact_sha256": checksum(artifact / "gosu"), "artifact_bytes": (artifact / "gosu").stat().st_size,
              "repeat_build_equal": True, "upstream_source_clean": True, "module_checksums_verified": True,
              "target": "linux/amd64", "cgo_enabled": False,
              "builder_identity_authenticated": False, "deployment_authorized": False}
    (work / "build-receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
