"""Browser-driven keyboard regression on an isolated, loopback-only fixture app.

Requires installed Playwright and Chrome. Never installs a browser or dependencies.
Task-entry focus is explicit; subsequent interaction uses browser keyboard input.
This is automation, not manual accessibility or screen-reader acceptance.
"""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from importlib.metadata import version
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]


def run(browser_path, output, restricted_runtime=False):
    from fastapi.testclient import TestClient
    from playwright.sync_api import sync_playwright
    from scripts import verify_roadmap_ui as proxy
    from securecloud.access import AccessSettings
    from securecloud.app import create_app

    output.mkdir(parents=True, exist_ok=False)
    results = []
    with TemporaryDirectory(prefix="securecloud-keyboard-") as temp:
        proxy.CLIENT = TestClient(create_app(Path(temp) / "fixture.sqlite", access_settings=AccessSettings()))
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(proxy.Handler, directory=str(ROOT / "securecloud/static")))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as engine:
                args = ["--disable-background-networking"]
                if restricted_runtime:
                    args.append("--no-sandbox")
                browser = engine.chromium.launch(executable_path=str(browser_path), headless=True, args=args)
                browser_version = browser.version
                try:
                    for width in (1440, 768, 390, 320):
                        context = browser.new_context(viewport={"width": width, "height": 900}, accept_downloads=True)
                        page = context.new_page()
                        checks = {}
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        base = f"http://127.0.0.1:{server.server_port}"
                        # Restrict page requests to the fixture server; no external source is needed.
                        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
                        def check(name, value):
                            checks[name] = bool(value)
                        def focused(selector):
                            return page.locator(selector).evaluate("node=>node===document.activeElement")
                        def open_navigation():
                            if width <= 850:
                                page.locator("#navigation-toggle").focus()
                                if page.locator("#workspace-navigation").is_hidden():
                                    page.keyboard.press("Space")
                                page.keyboard.press("Tab")
                            else:
                                page.locator("#navigation-search").focus()
                        def type_search(value):
                            page.keyboard.press("ControlOrMeta+A")
                            page.keyboard.type(value)

                        try:
                            page.goto(base + "/", wait_until="networkidle")
                            page.wait_for_function("document.getElementById('health').dataset.state==='available'")
                            page.keyboard.press("Tab")
                            check("first_tab_reaches_skip_link", focused(".skip-link"))
                            page.keyboard.press("Enter")
                            check("skip_link_moves_focus_to_workspace", focused("#overview") and page.url.endswith("#overview"))

                            open_navigation()
                            check("module_search_reached_by_keyboard", focused("#navigation-search"))
                            type_search("implementation")
                            page.keyboard.press("Tab")
                            check("search_tab_reaches_clear", focused("#navigation-search-clear"))
                            page.keyboard.press("Shift+Tab")
                            check("reverse_tab_returns_to_search", focused("#navigation-search"))
                            page.keyboard.press("Enter")
                            check("enter_routes_single_result", page.url.endswith("#implementation") and focused("#implementation-heading"))
                            check("destination_marked_current", page.locator('#workspace-navigation a[href="#implementation"]').get_attribute("aria-current") == "location")
                            if width <= 850:
                                check("compact_menu_closes_after_routing", page.locator("#workspace-navigation").is_hidden())

                            open_navigation()
                            type_search("no-such-module")
                            page.keyboard.press("Escape")
                            check("first_escape_clears_search", page.locator("#navigation-search").input_value() == "" and focused("#navigation-search"))
                            if width <= 850:
                                check("first_escape_keeps_menu_open", page.locator("#workspace-navigation").is_visible())
                                page.keyboard.press("Escape")
                                check("second_escape_closes_and_returns_focus", page.locator("#workspace-navigation").is_hidden() and focused("#navigation-toggle"))
                                page.keyboard.press("Space")
                                check("space_reopens_navigation", page.locator("#workspace-navigation").is_visible() and page.locator("#navigation-toggle").get_attribute("aria-expanded") == "true")
                                page.keyboard.press("Escape")

                            page.locator("#roadmap-search").focus()
                            page.keyboard.type("R04 PostgreSQL")
                            check("roadmap_keyboard_search", page.locator(".roadmap-card").count() == 1)
                            page.keyboard.press("Tab")
                            check("roadmap_tab_reaches_filter", focused("#roadmap-filter"))
                            page.keyboard.press("Tab")
                            check("roadmap_tab_reaches_reset", focused("#roadmap-reset"))
                            page.keyboard.press("Enter")
                            check("reset_restores_and_returns_focus", focused("#roadmap-search") and page.locator(".roadmap-card").count() == 30)
                            summary = page.locator(".roadmap-card summary").first
                            summary.focus()
                            page.keyboard.press("Space")
                            check("space_expands_native_details", summary.evaluate("node=>node.parentElement.open"))
                            page.keyboard.press("Enter")
                            check("enter_collapses_native_details", not summary.evaluate("node=>node.parentElement.open"))

                            page.locator("#environment-refresh").focus()
                            page.keyboard.press("Enter")
                            page.wait_for_function("!document.getElementById('environment-export').disabled")
                            check("environment_refresh_keeps_focus", focused("#environment-refresh"))
                            page.keyboard.press("Tab")
                            check("environment_table_reached_by_tab", focused('[aria-label="Runtime and reference versions"]'))
                            page.keyboard.press("Tab")
                            check("environment_export_reached_by_tab", focused("#environment-export"))
                            with page.expect_download() as download_event:
                                page.keyboard.press("Enter")
                            download = download_event.value
                            comparison = json.loads(download.path().read_text(encoding="utf-8"))
                            check("keyboard_export_is_version_metadata", comparison.get("available") is True and comparison.get("tests_executed") is False)
                            check("download_name_is_local_report", download.suggested_filename == "securecloud-environment-comparison.json")
                            check("focused_export_has_visible_outline", page.locator("#environment-export").evaluate("node=>{const s=getComputedStyle(node);return s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2}"))
                            page.keyboard.press("Shift+Tab")
                            check("reverse_tab_returns_to_environment_table", focused('[aria-label="Runtime and reference versions"]'))
                            check("no_horizontal_page_overflow", page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
                            check("no_page_script_errors", not errors)
                        except Exception as error:
                            checks["runner_completed"] = False
                            errors.append(type(error).__name__ + ": " + str(error)[:400])
                        finally:
                            results.append({"width": width, "checks": checks, "errors": errors, "passed": all(checks.values())})
                            context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            proxy.CLIENT.close()
            proxy.CLIENT = None
    report = {"scope": "Browser-driven keyboard input on isolated generated fixture data. Task-entry focus is programmatic. Not manual accessibility, screen-reader, physical-device or bearer-role acceptance.",
              "python": platform.python_version(), "playwright": version("playwright"), "browser": browser_version,
              "restricted_runtime": restricted_runtime, "results": results,
              "passed": all(row["passed"] for row in results)}
    (output / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report), flush=True)
    return report["passed"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-path", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory; existing output is never overwritten")
    parser.add_argument("--restricted-runtime", action="store_true", help="Disable the sandbox only in an isolated restricted test environment")
    args = parser.parse_args()
    return 0 if run(args.browser_path, args.output_dir, args.restricted_runtime) else 1


if __name__ == "__main__":
    raise SystemExit(main())
