"""Optional real-browser checks for the local synthetic architecture register."""
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import socket
import shutil

import uvicorn

from securecloud.app import create_app
from scripts.capture_portfolio import browser_executable
from scripts.verify_release import require


def verify():
    from playwright.sync_api import sync_playwright, expect
    executable = next((p for name in ("chromium", "google-chrome")
                       if (p := shutil.which(name))), None)
    if not executable:
        executable = str(browser_executable())
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("architecture-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    checks = {}
    with TemporaryDirectory() as tmp, socket.socket() as listener:
        app = create_app(Path(tmp) / "demo.sqlite3")
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)
        origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 15
            while not server.started:
                require(thread.is_alive() and monotonic() < deadline, "local service startup")
                sleep(.1)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=executable, headless=True,
                                             args=["--disable-background-networking"])
                try:
                    context = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
                    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/")
                    expect(page.locator("#health")).to_have_attribute("data-state", "available")
                    expect(page.locator("#architecture-export")).to_be_enabled()
                    page.get_by_role("link", name="Architecture governance", exact=True).click()
                    expect(page.locator("#architecture-count")).to_have_text("27 of 27 architecture requirements")
                    expect(page.locator("#architecture-domains article")).to_have_count(11)
                    expect(page.locator("#architecture-gates tr")).to_have_count(6)
                    expect(page.locator("#architecture-gates tr").last).to_contain_text("Not approved")
                    checks["register_and_gates"] = True
                    page.screenshot(path=str(output / "09-architecture-governance.png"), animations="disabled")
                    page.locator("#architecture-domain").select_option("Cloud")
                    expect(page.locator("#architecture-count")).to_have_text("3 of 27 architecture requirements")
                    page.locator("#architecture-status").select_option("proposed")
                    expect(page.locator("#architecture-count")).to_have_text("1 of 27 architecture requirements")
                    expect(page.locator("#architecture-rows")).to_contain_text("CLD-03")
                    checks["combined_filters"] = True
                    page.locator("#architecture-search").fill("nonexistent-example")
                    expect(page.locator("#architecture-count")).to_have_text("0 of 27 architecture requirements")
                    expect(page.locator("#architecture-rows")).to_contain_text("No matching architecture requirements.")
                    checks["search_empty_state"] = True
                    page.locator("#architecture-search").fill("")
                    with page.expect_download() as download:
                        page.locator("#architecture-export").click()
                    data = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
                    require(data["summary"]["total"] == 27 and not data["production_ready"], "complete register export")
                    checks["export_full_catalog_with_scope"] = True
                    page.locator("#architecture-domain").select_option("")
                    page.locator("#architecture-status").select_option("proposed")
                    expect(page.locator("#architecture-count")).to_have_text("11 of 27 architecture requirements")
                    page.screenshot(path=str(output / "10-architecture-proposed.png"), animations="disabled")
                    page.set_viewport_size({"width": 390, "height": 844})
                    require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "mobile document overflow")
                    checks["mobile_document_width"] = True
                    require(not errors, "no uncaught page errors")
                    checks["no_uncaught_page_errors"] = True
                    result = {"classification": "synthetic", "browser_version": browser.version,
                              "checks": checks, "passed": sum(checks.values()), "total": len(checks),
                              "production_ready": False, "scope": "Sampled UI interactions only; not production acceptance."}
                    (output / "browser-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                    context.close()
                finally:
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=10)
    print(json.dumps(result, indent=2), flush=True)
    print("Capture directory:", output.resolve(), flush=True)


if __name__ == "__main__":
    verify()
