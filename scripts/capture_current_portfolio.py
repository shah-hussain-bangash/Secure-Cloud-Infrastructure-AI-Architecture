"""Capture current fictional local pages with an isolated installed Edge/Chrome profile.

No Playwright or external URLs required. Does not read the user's normal browser
profile or existing application database. Images require manual visual inspection.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import struct
import uvicorn
from securecloud.app import create_app
from scripts.capture_portfolio import browser_executable

VIEWS = (
    ("signin-desktop", "/signin.html", 1440, 1000),
    ("overview-desktop", "/", 1440, 1000),
    ("signin-narrow", "/signin.html", 390, 844),
    ("overview-narrow", "/", 390, 844),
)


def png_dimensions(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("Expected PNG screenshot.")
    return list(struct.unpack(">II",data[16:24]))


def capture():
    browser = browser_executable()
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("current-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    records = []
    with TemporaryDirectory(prefix="securecloud-current-") as tmp, socket.socket() as listener:
        root=Path(tmp)
        app=create_app(root/"capture.sqlite3")
        listener.bind(("127.0.0.1",0))
        listener.listen(128)
        origin=f"http://127.0.0.1:{listener.getsockname()[1]}"
        server=uvicorn.Server(uvicorn.Config(app,log_level="warning",lifespan="off"))
        worker=Thread(target=server.run,kwargs={"sockets":[listener]},daemon=True)
        worker.start()
        try:
            deadline=monotonic()+15
            while not server.started:
                if not worker.is_alive() or monotonic()>=deadline:
                    raise RuntimeError("Local capture server did not start.")
                sleep(.1)
            for name,route,width,height in VIEWS:
                path=(output/(name+".png")).resolve()
                command=[str(browser),"--headless=new","--disable-gpu","--disable-extensions",
                         "--disable-background-networking","--no-first-run","--no-default-browser-check",
                         f"--window-size={width},{height}","--force-device-scale-factor=1",
                         "--virtual-time-budget=8000","--user-data-dir="+str(root/name),
                         "--screenshot="+str(path),origin+route]
                completed=subprocess.run(command,capture_output=True,timeout=60,check=False)
                if completed.returncode!=0 or not path.is_file():
                    raise RuntimeError("Screenshot capture failed: "+name)
                records.append({"file":path.name,"page":route,"requested_window":[width,height],"png_dimensions":png_dimensions(path)})
                print(str(path),flush=True)
        finally:
            server.should_exit=True
            worker.join(timeout=10)
    manifest={"classification":"synthetic","browser":browser.name,"captures":records,
              "scope":"Headless screenshot samples only. No interaction checks, mobile device emulation, accessibility audit or production acceptance."}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(manifest,indent=2),flush=True)
    print("Capture directory: "+str(output.resolve()),flush=True)


if __name__=="__main__":
    capture()
