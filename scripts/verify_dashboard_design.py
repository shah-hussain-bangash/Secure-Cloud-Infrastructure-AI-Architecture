"""Exercise dashboard layout/navigation on disposable synthetic data in Chromium.

Optional Playwright runner. Every request is restricted to the owned loopback
server; no credentials, external APIs, real infrastructure or user profiles.
Screenshots contain generated fixture data only. Not a full accessibility audit.
"""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import uvicorn
from securecloud.app import create_app

WIDTHS = (1440, 1024, 850, 768, 390, 320)


def verify(browser_path, output):
    from playwright.sync_api import sync_playwright, expect

    output.mkdir(parents=True, exist_ok=False)
    checks, errors, screenshots, geometry = [], [], [], []

    def check(name, condition):
        checks.append({"name": name, "passed": bool(condition)})
        if not condition:
            raise AssertionError(name)

    result = {"classification": "synthetic_dashboard_browser_verification",
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "playwright_version": version("playwright"),
              "viewports": [[w, 1100 if w > 850 else 844] for w in WIDTHS],
              "checks": checks, "geometry": geometry, "page_errors": errors,
              "screenshots": screenshots, "external_requests_allowed": False,
              "production_approved": False, "full_accessibility_audit": False}
    try:
        with TemporaryDirectory(prefix="securecloud-design-") as tmp, socket.socket() as listener:
            app = create_app(Path(tmp) / "generated.sqlite3")
            listener.bind(("127.0.0.1", 0)); listener.listen(128)
            origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
            worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            worker.start()
            try:
                deadline = monotonic() + 15
                while not server.started:
                    if not worker.is_alive() or monotonic() > deadline:
                        raise RuntimeError("Owned local server did not start")
                    sleep(.05)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=str(browser_path), headless=True,
                                                 args=["--disable-background-networking"])
                    result["browser_version"] = browser.version
                    try:
                        for width in WIDTHS:
                            height = 1100 if width > 850 else 844
                            context = browser.new_context(viewport={"width": width, "height": height},
                                                          reduced_motion="reduce")
                            context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
                            page = context.new_page()
                            page.on("pageerror", lambda error: errors.append(str(error)))
                            try:
                                page.goto(origin + "/")
                                expect(page.locator("#health")).to_have_attribute("data-state", "available")
                                expect(page.locator(".portfolio-metric")).to_have_count(8)
                                expect(page.locator("#workspace-error")).to_be_hidden()
                                check(f"{width}_real_report_counts", page.locator("#assets-count").inner_text() == "3")
                                expect(page.locator("#workspace-location")).to_have_text("Architecture overview")
                                expect(page.locator("#workspace-return")).to_be_hidden()
                                expect(page).to_have_title("Architecture overview | SecureCloud AI")
                                check(f"{width}_initial_context", True)
                                measurements = page.evaluate("""() => {
                                    const root=document.documentElement;
                                    const outside=[...document.querySelectorAll('.page-lead,.banner,.portfolio-metric,.portfolio-capabilities article,.portfolio-tour li,.topbar')]
                                      .filter(e=>{const r=e.getBoundingClientRect();return r.left < -1 || r.right > root.clientWidth+1;})
                                      .map(e=>e.className);
                                    return {client:root.clientWidth,scroll:root.scrollWidth,outside};
                                }""")
                                geometry.append({"width": width, **measurements})
                                check(f"{width}_no_horizontal_overflow", measurements["scroll"] <= measurements["client"]+1 and not measurements["outside"])
                                if width in (1440, 390):
                                    name=f"dashboard-{width}.png"
                                    page.screenshot(path=str(output/name), animations="disabled")
                                    screenshots.append(name)
                                if width == 1440:
                                    page.locator(".portfolio-capabilities").scroll_into_view_if_needed()
                                    page.screenshot(path=str(output/"dashboard-capabilities.png"), animations="disabled")
                                    screenshots.append("dashboard-capabilities.png")
                                nav=page.locator("#workspace-navigation")
                                toggle=page.locator("#navigation-toggle")
                                compact=width <= 850

                                def open_menu():
                                    if compact and not nav.is_visible():
                                        toggle.click()

                                if compact:
                                    expect(nav).to_be_hidden()
                                    expect(toggle).to_have_attribute("aria-expanded", "false")
                                page.locator('.hero-actions a[href="#architecture-map"]').click()
                                expect(page.locator("#architecture-map h2").first).to_be_focused()
                                expect(page.locator("#workspace-location")).to_have_text("Architecture map")
                                expect(page).to_have_title("Architecture map | SecureCloud AI")
                                page.locator("#workspace-return").click()
                                expect(page.locator("#overview")).to_be_focused()
                                expect(page.locator("#workspace-return")).to_be_hidden()
                                check(f"{width}_hero_and_return_focus", True)
                                open_menu()
                                field=page.locator("#navigation-search")
                                field.fill("technical debt")
                                expect(nav.locator(".nav-group a:visible")).to_have_count(1)
                                field.press("Enter")
                                expect(page.locator("#technology-standards h2").first).to_be_focused()
                                expect(nav.locator('a[href="#technology-standards"]')).to_have_attribute("aria-current", "location")
                                if compact:
                                    expect(nav).to_be_hidden()
                                open_menu(); field.focus(); field.press("Escape")
                                expect(field).to_have_value("")
                                if compact:
                                    field.press("Escape")
                                    expect(toggle).to_be_focused()
                                    expect(nav).to_be_hidden()
                                check(f"{width}_search_enter_escape_focus", True)
                                for target in nav.locator(".nav-group a").evaluate_all("nodes => nodes.map(n=>n.getAttribute('href'))"):
                                    open_menu()
                                    link=nav.locator(f'a[href="{target}"]')
                                    link.click()
                                    expect(link).to_have_attribute("aria-current", "location")
                                    focus=page.locator(target) if target == "#overview" else page.locator(target+" h2").first
                                    expect(focus).to_be_focused()
                                    label="Architecture overview" if target == "#overview" else link.inner_text().strip()
                                    expect(page.locator("#workspace-location")).to_have_text(label)
                                    expect(page).to_have_title(label+" | SecureCloud AI")
                                    # Destination headings must clear the persistent header.
                                    bounds=focus.bounding_box(); bar=page.locator(".topbar").bounding_box()
                                    check(f"{width}_unobscured_{target[1:]}", bounds["y"] >= bar["y"]+bar["height"]-1)
                                    if compact:
                                        expect(nav).to_be_hidden()
                                    check(f"{width}_navigation_{target[1:]}", True)
                                # Non-sidebar destinations use their section heading for context.
                                page.locator('.workspace-shortcuts a[href="#offline-cloud"]').click()
                                expected=page.locator("#offline-cloud h2").first.inner_text().strip()
                                expect(page.locator("#workspace-location")).to_have_text(expected)
                                expect(page.locator("#offline-cloud h2").first).to_be_focused()
                                page.locator("#workspace-return").click()
                                page.go_back()
                                expect(page.locator("#workspace-location")).to_have_text(expected)
                                page.go_forward()
                                expect(page.locator("#workspace-location")).to_have_text("Architecture overview")
                                check(f"{width}_shortcut_and_history_context", True)
                                page.evaluate("location.hash='#missing-destination'")
                                expect(page.locator("#workspace-location")).to_have_text("Architecture workspace")
                                page.locator("#workspace-return").click()
                                expect(page.locator("#overview")).to_be_focused()
                                check(f"{width}_unknown_fragment_recovery", True)
                                # Capture a real module with persistent destination context.
                                open_menu()
                                nav.locator('a[href="#technology-standards"]').click()
                                if width in (1440,390):
                                    name=f"dashboard-context-{width}.png"
                                    page.screenshot(path=str(output/name), animations="disabled")
                                    screenshots.append(name)
                                # Header refresh must still update existing report state.
                                page.locator("#refresh").click()
                                expect(page.locator("#health")).to_have_attribute("data-state", "available")
                                expect(page.locator("#refresh")).to_be_enabled()
                                expect(page.locator(".portfolio-metric")).to_have_count(8)
                                check(f"{width}_refresh_retains_data", True)
                                if width == 1440:
                                    page.emulate_media(forced_colors="active")
                                    check("forced_colors_current_destination_visible", nav.locator('a[aria-current="location"]').is_visible())
                            finally:
                                context.close()
                        check("no_uncaught_javascript_errors", not errors)
                    finally:
                        browser.close()
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                result["owned_server_stopped"] = not worker.is_alive()
        result["passed"] = all(c["passed"] for c in checks) and result["owned_server_stopped"]
    except Exception as error:
        result["passed"] = False
        result["failure"] = str(error)
        raise
    finally:
        (output/"verification.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({k:v for k,v in result.items() if k not in {"checks","geometry"}}))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args=parser.parse_args()
    verify(args.browser, args.output)
