"""Download a bounded official tracker snapshot for local vendor-status review."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

URL = "https://security-tracker.debian.org/tracker/data/json"
MAX_BYTES = 128 * 1024 * 1024


def fetch(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    checksum = hashlib.sha256()
    count = 0
    with urlopen(URL, timeout=120) as response, (directory / "tracker.json").open("xb") as output:
        if response.geturl() != URL:
            raise ValueError("Unexpected tracker redirect")
        headers = {"last_modified": response.headers.get("Last-Modified"),
                   "date": response.headers.get("Date"), "content_type": response.headers.get("Content-Type")}
        while chunk := response.read(1024 * 1024):
            count += len(chunk)
            if count > MAX_BYTES:
                raise ValueError("Tracker exceeds the download bound; do not use partial bytes")
            checksum.update(chunk)
            output.write(chunk)
    receipt = {"url": URL, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
               "bytes": count, "sha256": checksum.hexdigest(), "headers": headers}
    (directory / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-directory", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(fetch(args.new_directory)))
