"""Optional Playwright browser rehearsal in a disposable generated workspace.

Uses an installed Edge/Chrome executable, isolated browser context and loopback.
No existing user database or browser profile is read. All page requests outside
the temporary local origin are blocked. Requires the optional playwright package.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import uvicorn
from securecloud.app import create_app
from scripts.capture_portfolio import browser_executable
from scripts.verify_release import require


def verify():
    from playwright.sync_api import sync_playwright, expect

    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("browser-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    checks = {}
    files = []

    def passed(name):
        checks[name] = True

    with TemporaryDirectory(prefix="securecloud-browser-") as tmp, socket.socket() as listener:
        app = create_app(Path(tmp) / "browser.sqlite3")
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)
        origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 15
            while not server.started:
                require(worker.is_alive() and monotonic() < deadline, "browser rehearsal startup")
                sleep(0.1)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=str(browser_executable()),
                                             headless=True, args=["--disable-background-networking"])
                try:
                    context = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
                    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/")
                    def loaded():
                        expect(page.locator("#health")).to_have_attribute("data-state", "available")
                        expect(page.locator("#refresh")).to_be_enabled()
                        expect(page.locator("#workspace-error")).to_be_hidden()
                    loaded()
                    expect(page.locator("#assets-count")).to_have_text("3")
                    expect(page.locator("#intake-total")).to_have_text("5 records")
                    passed("overview_loaded")

                    def navigate(section):
                        link = page.locator(f'nav a[href="#{section}"]')
                        link.click()
                        expect(link).to_have_attribute("aria-current", "location")
                        expect(page.locator(f"#{section}")).to_be_visible()

                    def capture(name):
                        page.screenshot(path=str(output / name), animations="disabled")
                        files.append(name)
                        print(name, flush=True)

                    navigate("domains")
                    expect(page.locator("#domain-list .domain-card")).to_have_count(3)
                    capture("02-infrastructure.png")
                    navigate("cloud")
                    page.locator("#cloud-provider").select_option("AWS")
                    expect(page.locator("#cloud-count")).to_have_text("2 of 6 generated resources")
                    page.locator("#cloud-search").fill("no-match")
                    expect(page.locator("#cloud-count")).to_have_text("0 of 6 generated resources")
                    page.locator("#cloud-search").fill("")
                    page.locator("#cloud-provider").select_option("")
                    expect(page.locator("#cloud-count")).to_have_text("6 of 6 generated resources")
                    passed("cloud_filter_and_empty_state")
                    navigate("connectors")
                    expect(page.locator("#connector-inventory tr")).to_have_count(6)
                    expect(page.locator("#connector-scenarios tr")).to_have_count(14)
                    capture("03-cloud-connectors.png")
                    passed("cloud_connector_tables")
                    navigate("inventory")
                    page.locator("#category-filter").select_option("compliance-review")
                    expect(page.locator("#event-count")).to_have_text("1 of 3 generated events")
                    page.locator("#evidence-search").fill("no-match")
                    expect(page.locator("#events")).to_contain_text("No matching evidence")
                    page.locator("#evidence-search").fill("")
                    passed("evidence_filter_and_empty_state")
                    page.get_by_role("button", name="Select evidence").click()
                    expect(page.locator("#event-select")).to_have_value("EVT-DEMO-02")
                    expect(page.locator("#note")).to_be_focused()
                    passed("evidence_selection_and_focus")
                    page.locator("#note").fill("Fictional browser rehearsal note")
                    page.get_by_role("button", name="Create demo case").click()
                    expect(page.locator("#feedback")).to_have_text("Synthetic case created.")
                    expect(page.locator("#case-list")).to_contain_text("IN_REVIEW")
                    loaded()
                    passed("case_created_in_browser")
                    navigate("assistant")
                    page.locator("#draft-create").click()
                    expect(page.locator("#draft-feedback")).to_have_text("Versioned synthetic draft created.")
                    expect(page.locator("#draft-list")).to_contain_text("PENDING_DEMO")
                    expect(page.locator("#draft-list")).to_contain_text("exact_evidence_match")
                    loaded()
                    capture("04-advisory-review.png")
                    page.get_by_label("Fictional draft review rationale").fill("Fictional browser rationale")
                    page.get_by_role("button", name="Accept demo draft").click()
                    expect(page.locator("#draft-list")).to_contain_text("ACCEPTED_DEMO")
                    expect(page.locator("#case-list")).to_contain_text("IN_REVIEW")
                    loaded()
                    passed("draft_review_separate_from_case")
                    navigate("cases")
                    page.get_by_label("Fictional review rationale", exact=True).fill("Fictional browser case review")
                    page.get_by_role("button", name="Approve demo", exact=True).click()
                    expect(page.locator("#case-list")).to_contain_text("APPROVED_DEMO")
                    loaded()
                    passed("separate_case_review")
                    navigate("ai-governance")
                    expect(page.locator("#ai-scenarios tr")).to_have_count(16)
                    capture("05-ai-governance.png")
                    navigate("identity")
                    expect(page.locator("#identity-decisions tr")).to_have_count(18)
                    capture("06-identity-policy.png")
                    passed("governance_tables")
                    navigate("reports")
                    with page.expect_download() as download:
                        page.locator("#export").click()
                    report = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
                    require(report["case_counts"]["APPROVED_DEMO"] == 1, "report case count")
                    require("Fictional browser rehearsal note" not in json.dumps(report) and "Fictional browser rationale" not in json.dumps(report), "report note exclusion")
                    passed("aggregate_download")
                    capture("07-governance-report.png")
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.goto(origin + "/")
                    loaded()
                    require(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "mobile page overflow")
                    capture("08-mobile-overview.png")
                    passed("mobile_no_document_overflow")
                    require(not errors, "no uncaught page errors")
                    passed("no_uncaught_page_errors")
                    context.close()
                    result = {"classification": "synthetic", "method": "Actual browser interaction with generated data in a temporary loopback-only workspace",
                              "browser": browser_executable().name, "browser_version": browser.version,
                              "checks": checks, "passed": sum(checks.values()), "total": len(checks),
                              "screenshots": files, "production_ready": False,
                              "limitation": "Sampled browser interactions only; not a full accessibility, security or production acceptance audit."}
                    (output / "browser-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                finally:
                    browser.close()
        finally:
            server.should_exit = True
            worker.join(timeout=10)
    print(json.dumps(result, indent=2), flush=True)
    print("Capture directory: " + str(output.resolve()), flush=True)


if __name__ == "__main__":
    verify()
