"""Capture the local synthetic reference portal with an installed Chromium browser.

Creates a disposable workspace, seeds it through the existing reference workflow,
binds a temporary loopback port and uses a separate temporary browser profile.
Does not read the user's workspace, normal browser profile, or external websites.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from urllib.request import urlopen

from fastapi.testclient import TestClient
import uvicorn
from securecloud.app import create_app
from scripts.verify_release import run_workflow, require

VIEWS = (
    ("01-overview", ""),
    ("02-infrastructure", "#domains"),
    ("03-cloud-connectors", "#connectors"),
    ("04-advisory-review", "#assistant"),
    ("05-ai-governance", "#ai-governance"),
    ("06-identity-policy", "#identity"),
)


def browser_executable():
    for env, name in (
        ("ProgramFiles(x86)", "Microsoft/Edge/Application/msedge.exe"),
        ("ProgramFiles", "Microsoft/Edge/Application/msedge.exe"),
        ("ProgramFiles", "Google/Chrome/Application/chrome.exe"),
        ("ProgramFiles(x86)", "Google/Chrome/Application/chrome.exe"),
    ):
        home = os.environ.get(env)
        if home and (candidate := Path(home) / name).is_file():
            return candidate
    raise RuntimeError("Install Microsoft Edge or Google Chrome using your normal IT process before capturing.")


def capture():
    browser = browser_executable()
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="securecloud-capture-") as tmp:
        root = Path(tmp)
        app = create_app(root / "capture.sqlite3")
        with TestClient(app) as client:
            run_workflow(client)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(128)
            port = listener.getsockname()[1]
            origin = f"http://127.0.0.1:{port}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
            worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            worker.start()
            try:
                deadline = monotonic() + 15
                while not server.started:
                    require(worker.is_alive() and monotonic() < deadline, "local capture server startup")
                    sleep(0.1)
                with urlopen(origin + "/api/health", timeout=3) as response:
                    require(response.status == 200, "capture server health")
                for filename, fragment in VIEWS:
                    path = (output / (filename + ".png")).resolve()
                    command = [
                        str(browser), "--headless=new", "--disable-gpu",
                        "--disable-extensions", "--disable-background-networking",
                        "--no-first-run", "--no-default-browser-check",
                        "--window-size=1440,1000", "--force-device-scale-factor=1",
                        "--virtual-time-budget=5000",
                        "--user-data-dir=" + str(root / filename),
                        "--screenshot=" + str(path), origin + "/" + fragment,
                    ]
                    completed = subprocess.run(command, capture_output=True, timeout=45, check=False)
                    require(completed.returncode == 0 and path.is_file()
                            and path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n",
                            "screenshot " + filename)
                    print(str(path), flush=True)
                manifest = {
                    "classification": "synthetic",
                    "method": "Actual local headless Chromium screenshots of fresh generated records",
                    "browser": browser.name,
                    "viewport": [1440, 1000],
                    "files": [name + ".png" for name, _ in VIEWS],
                    "visual_review": "Inspect each image before publication; capture does not establish interaction acceptance.",
                }
                (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            finally:
                server.should_exit = True
                worker.join(timeout=10)
    print("Capture directory: " + str(output.resolve()), flush=True)


if __name__ == "__main__":
    capture()
