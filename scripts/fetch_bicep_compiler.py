"""Fetch one pinned standalone Bicep compiler; never invokes Azure CLI or sign-in."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-directory", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "infra/azure/toolchain.json").read_text())
    names = {"Windows": "bicep-win-x64.exe", "Linux": "bicep-linux-x64"}
    if platform.machine().lower() not in {"amd64", "x86_64"} or platform.system() not in names:
        raise SystemExit("Only the recorded Windows/Linux x64 compilers are supported")
    asset = next(a for a in manifest["assets"] if a["name"] == names[platform.system()])
    args.new_directory.mkdir(parents=True, exist_ok=False)
    target = args.new_directory / ("bicep.exe" if platform.system() == "Windows" else "bicep")
    digest = hashlib.sha256()
    count = 0
    with urlopen(asset["url"], timeout=120) as response, target.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            count += len(chunk)
            if count > 256 * 1024 * 1024:
                raise SystemExit("Compiler exceeds download bound; discard the partial acquisition")
            digest.update(chunk)
            output.write(chunk)
    if digest.hexdigest() != asset["sha256"]:
        raise SystemExit("Compiler hash mismatch; binary must not be executed")
    if platform.system() == "Linux":
        target.chmod(0o700)
    receipt = {"version": manifest["bicep_version"], "asset": asset["name"], "sha256": digest.hexdigest(),
               "bytes": count, "source": asset["url"], "hash_matches_recorded_release_asset": True}
    (args.new_directory / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
