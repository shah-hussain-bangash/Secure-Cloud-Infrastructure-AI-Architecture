"""Sampled responsive and keyboard checks in an isolated local browser.

Requires optional Playwright and installed Chromium-family browser. Uses a
disposable synthetic workspace and no external page requests. Not a full
accessibility audit or assistive-technology evaluation.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import socket
import uvicorn
from securecloud.app import create_app
from scripts.capture_portfolio import browser_executable
from scripts.verify_release import require


def verify():
    from playwright.sync_api import sync_playwright, expect
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("navigation-%Y%m%d-%H%M%S-%f")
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
                browser = pw.chromium.launch(executable_path=str(browser_executable()), headless=True,
                                             args=["--disable-background-networking"])
                try:
                    context = browser.new_context(viewport={"width": 1440, "height": 1000})
                    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/")
                    expect(page.locator("#health")).to_have_attribute("data-state", "available")
                    nav = page.locator("#workspace-navigation")
                    toggle = page.locator("#navigation-toggle")
                    expect(nav).to_be_visible()
                    expect(toggle).to_be_hidden()
                    checks["desktop_navigation_visible"] = True
                    page.keyboard.press("Tab")
                    expect(page.get_by_role("link", name="Skip to workspace")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#overview")).to_be_focused()
                    checks["keyboard_skip_link"] = True
                    desktop_link = nav.get_by_role("link", name="Architecture governance", exact=True)
                    desktop_link.focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("#architecture h2")).to_be_focused()
                    expect(desktop_link).to_have_attribute("aria-current", "location")
                    checks["keyboard_desktop_destination_focus"] = True
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.goto(origin + "/")
                    expect(page.locator("#health")).to_have_attribute("data-state", "available")
                    expect(nav).to_be_hidden()
                    expect(toggle).to_be_visible()
                    expect(toggle).to_have_attribute("aria-expanded", "false")
                    require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "mobile document width")
                    checks["mobile_initial_collapsed_and_width"] = True
                    page.screenshot(path=str(output / "10-mobile-navigation.png"), animations="disabled")
                    toggle.focus()
                    page.keyboard.press("Enter")
                    expect(nav).to_be_visible()
                    expect(toggle).to_have_attribute("aria-expanded", "true")
                    page.keyboard.press("Tab")
                    expect(nav.get_by_role("link", name="Overview", exact=True)).to_be_focused()
                    page.keyboard.press("Escape")
                    expect(nav).to_be_hidden()
                    expect(toggle).to_be_focused()
                    checks["keyboard_toggle_and_escape_focus"] = True
                    page.keyboard.press("Enter")
                    mobile_link = nav.get_by_role("link", name="Architecture governance", exact=True)
                    mobile_link.focus()
                    page.keyboard.press("Enter")
                    expect(nav).to_be_hidden()
                    expect(toggle).to_have_attribute("aria-expanded", "false")
                    expect(page.locator("#architecture h2")).to_be_focused()
                    expect(nav.locator('a[href="#architecture"]')).to_have_attribute("aria-current", "location")
                    checks["mobile_destination_focus"] = True
                    page.set_viewport_size({"width": 1440, "height": 1000})
                    expect(nav).to_be_visible()
                    expect(toggle).to_be_hidden()
                    checks["wide_viewport_restores_navigation"] = True
                    require(not errors,"no uncaught page errors")
                    checks["no_uncaught_page_errors"] = True
                    result = {"classification": "synthetic", "browser_version": browser.version,
                              "checks": checks, "passed": sum(checks.values()), "total": len(checks),
                              "production_ready": False, "full_accessibility_audit": False,
                              "scope": "Sampled keyboard and responsive interactions only."}
                    (output / "browser-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                    context.close()
                finally:
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=10)
    print(json.dumps(result,indent=2),flush=True)
    print("Capture directory:",output.resolve(),flush=True)


if __name__ == "__main__":
    verify()
