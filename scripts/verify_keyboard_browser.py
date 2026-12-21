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


def run(browser_path, output, restricted_runtime=False, delivery=False, operations=False, snapshots=False):
    from fastapi.testclient import TestClient
    from playwright.sync_api import sync_playwright
    from scripts import verify_roadmap_ui as proxy
    from securecloud.access import AccessSettings
    from securecloud.app import create_app

    from securecloud.review_package import describe_package
    source_id=describe_package(ROOT)['content_id']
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
                            if delivery:
                                page.locator('.workspace-shortcuts a[href="#enterprise-acceptance"]').focus()
                                page.keyboard.press("Enter")
                                check("delivery_shortcut_focuses_region",focused("#enterprise-acceptance") and page.url.endswith("#enterprise-acceptance"))
                                page.keyboard.press("Tab")
                                check("delivery_entry_reaches_refresh",focused("#delivery-refresh"))
                                page.keyboard.press("Enter")
                                page.wait_for_function("!document.getElementById('delivery-handoff-export').disabled")
                                check("delivery_refresh_keeps_focus",focused("#delivery-refresh"))
                                check("delivery_load_settles_busy_state",page.locator("#enterprise-acceptance").get_attribute("aria-busy")=="false")
                                page.keyboard.press("Tab")
                                check("delivery_selector_reached_by_tab",focused("#delivery-phase"))
                                page.keyboard.press("Home")
                                page.keyboard.press("ArrowDown")
                                check("delivery_native_select_changes_phase",page.locator("#delivery-phase").input_value()=="R02")
                                check("delivery_concise_phase_announcement","R02:" in page.locator("#delivery-phase-status").inner_text() and "Phase 2 of 10." in page.locator("#delivery-phase-status").inner_text() and page.locator("#delivery-detail").get_attribute("aria-live") is None)
                                page.keyboard.press("End")
                                check("delivery_native_end_reaches_last_phase",page.locator("#delivery-phase").input_value()=="R10" and page.locator("#delivery-next").is_disabled())
                                page.keyboard.press("ArrowUp")
                                page.keyboard.press("Tab")
                                check("delivery_previous_in_tab_order",focused("#delivery-previous"))
                                page.keyboard.press("Tab")
                                check("delivery_next_in_tab_order",focused("#delivery-next"))
                                page.keyboard.press("Enter")
                                check("delivery_last_boundary_restores_selector",page.locator("#delivery-phase").input_value()=="R10" and page.locator("#delivery-next").is_disabled() and focused("#delivery-phase"))
                                page.keyboard.press("Home")
                                page.keyboard.press("ArrowDown")
                                page.keyboard.press("Tab")
                                page.keyboard.press("Space")
                                check("delivery_first_boundary_restores_selector",page.locator("#delivery-phase").input_value()=="R01" and page.locator("#delivery-previous").is_disabled() and focused("#delivery-phase"))
                                check("delivery_selector_focus_outline",page.locator("#delivery-phase").evaluate("node=>{const s=getComputedStyle(node);return s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2}"))
                                page.keyboard.press("Tab")
                                check("delivery_disabled_previous_skipped",focused("#delivery-next"))
                                page.keyboard.press("Tab")
                                check("delivery_handoff_in_tab_order",focused("#delivery-handoff-export"))
                                with page.expect_download() as download_event:
                                    page.keyboard.press("Space")
                                download=download_event.value
                                handoff=json.loads(download.path().read_text(encoding="utf-8"))
                                check("delivery_keyboard_handoff_has_all_phases",len(handoff.get("phases",[]))==10 and handoff.get("enterprise_release_approved") is False and download.suggested_filename=="securecloud-local-delivery-handoff.json")
                                check("delivery_export_keeps_focus",focused("#delivery-handoff-export"))
                                page.evaluate("""()=>{
                                  window.keyboardOriginalRequest=window.securecloudRequest;
                                  window.keyboardReleasePilot=null;
                                  window.securecloudRequest=(path,options)=>path==='/api/pilot/rehearse'
                                    ?new Promise(resolve=>{window.keyboardReleasePilot=()=>resolve(window.keyboardOriginalRequest(path,options));})
                                    :window.keyboardOriginalRequest(path,options);
                                }""")
                                page.locator("#delivery-run-pilot").focus()
                                page.keyboard.press("Space")
                                page.wait_for_function("typeof window.keyboardReleasePilot==='function'")
                                check("delivery_pilot_keyboard_focus_retained",focused("#delivery-pilot-summary"))
                                check("delivery_pilot_busy_explicit",page.locator("#delivery-run-pilot").is_disabled() and page.locator("#delivery-run-pilot").get_attribute("aria-busy")=="true" and page.locator(".delivery-metrics article").last.locator("strong").inner_text()=="Running")
                                page.keyboard.press("Space")
                                check("delivery_native_pilot_details_keyboard",page.locator("#delivery-pilot-details").evaluate("node=>node.open"))
                                for _ in range(16):
                                    if focused("#delivery-phase"):break
                                    page.keyboard.press("Shift+Tab")
                                check("delivery_can_leave_pending_pilot",focused("#delivery-phase"))
                                page.keyboard.press("ArrowDown")
                                check("delivery_pending_pilot_allows_phase_browsing",page.locator("#delivery-phase").input_value()=="R02")
                                page.keyboard.press("Shift+Tab")
                                check("delivery_user_can_move_focus_during_request",focused("#delivery-refresh"))
                                page.evaluate("window.keyboardReleasePilot()")
                                page.wait_for_function("document.getElementById('delivery-feedback').textContent.includes('pilot passed')&&!document.getElementById('delivery-run-pilot').disabled")
                                check("delivery_completion_preserves_user_focus",focused("#delivery-refresh"))
                                check("delivery_completion_preserves_selected_phase",page.locator("#delivery-phase").input_value()=="R02")
                                check("delivery_completion_clears_busy_state",page.locator("#delivery-run-pilot").get_attribute("aria-busy")=="false" and page.locator("#enterprise-acceptance").get_attribute("aria-busy")=="false")
                                check("delivery_pilot_evidence_is_generated",page.locator("#delivery-pilot-checks li").count()>=15 and "Generated records only" in page.locator("#delivery-pilot-checks").inner_text())
                                page.evaluate("()=>{window.securecloudRequest=window.keyboardOriginalRequest;}")
                                page.route("**/api/development-status",lambda route:route.fulfill(status=503,content_type="application/json",body='{"detail":"Generated unavailable response"}'))
                                page.keyboard.press("Enter")
                                page.wait_for_function("document.getElementById('delivery-source').textContent==='Unavailable'")
                                check("delivery_error_preserves_refresh_focus",focused("#delivery-refresh") and page.locator("#delivery-handoff-export").is_disabled() and page.locator("#delivery-phase").is_disabled())
                                check("delivery_error_settles_busy_and_announces",page.locator("#enterprise-acceptance").get_attribute("aria-busy")=="false" and "unavailable" in page.locator("#delivery-phase-status").inner_text())
                                page.unroute("**/api/development-status")
                                page.keyboard.press("Enter")
                                page.wait_for_function("!document.getElementById('delivery-handoff-export').disabled")
                                check("delivery_keyboard_retry_recovers",focused("#delivery-refresh") and page.locator("#delivery-phase").input_value()=="R02")
                                current_source=page.locator("#delivery-source").inner_text()
                                page.evaluate("""async()=>{
                                  const response=await window.securecloudRequest('/api/development-status');
                                  const stale=await response.json();stale.source_id='STALE-KEYBOARD-RESULT';
                                  window.keyboardReleaseOld=null;let first=true;
                                  window.keyboardOriginalRequest=window.securecloudRequest;
                                  window.securecloudRequest=(path,options)=>{
                                    if(path==='/api/development-status'&&first){first=false;return new Promise(resolve=>{window.keyboardReleaseOld=()=>resolve(new Response(JSON.stringify(stale),{status:200}));});}
                                    return window.keyboardOriginalRequest(path,options);
                                  };
                                }""")
                                page.keyboard.press("Enter")
                                page.wait_for_function("typeof window.keyboardReleaseOld==='function'")
                                check("delivery_pending_refresh_busy",page.locator("#enterprise-acceptance").get_attribute("aria-busy")=="true" and focused("#delivery-refresh"))
                                page.keyboard.press("Enter")
                                page.wait_for_function("document.getElementById('enterprise-acceptance').getAttribute('aria-busy')==='false'")
                                page.evaluate("window.keyboardReleaseOld()")
                                page.wait_for_function("document.getElementById('delivery-source').textContent!=='Loading'")
                                check("delivery_late_response_does_not_overwrite",page.locator("#delivery-source").inner_text()==current_source and focused("#delivery-refresh") and page.locator("#enterprise-acceptance").get_attribute("aria-busy")=="false")
                                page.evaluate("()=>{window.securecloudRequest=window.keyboardOriginalRequest;}")
                                check("delivery_control_target_sizes",page.locator("#enterprise-acceptance button,#enterprise-acceptance select,#delivery-pilot-summary").evaluate_all("nodes=>nodes.every(n=>n.getBoundingClientRect().height>=44)"))
                                check("delivery_announcement_is_atomic",page.locator("#delivery-phase-status").get_attribute("aria-atomic")=="true" and page.locator("#delivery-phase-status").get_attribute("role")=="status")
                                check("delivery_no_horizontal_overflow",page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
                                check("delivery_no_script_errors",not errors)
                            if operations:
                                page.locator('.workspace-shortcuts a[href="#operations"]').focus()
                                page.keyboard.press("Enter")
                                check("operations_shortcut_moves_focus",focused("#operations"))
                                page.keyboard.press("Tab")
                                check("operations_keyboard_reaches_refresh",focused("#operations-refresh"))
                                page.keyboard.press("Enter")
                                page.wait_for_function("!document.getElementById('operations-export').disabled")
                                check("operations_refresh_keeps_focus",focused("#operations-refresh"))
                                page.keyboard.press("Tab")
                                check("operations_keyboard_reaches_export",focused("#operations-export"))
                                with page.expect_download() as download_event:
                                    page.keyboard.press("Space")
                                download=download_event.value
                                report=json.loads(download.path().read_text(encoding="utf-8"))
                                check("operations_keyboard_export_scope",report.get("classification")=="private_local_operations_snapshot" and report.get("production_ready") is False and report.get("metrics",{}).get("persistent") is False)
                                check("operations_download_filename",download.suggested_filename=="securecloud-private-local-operations.json")
                                page.keyboard.press("Tab")
                                check("operations_route_table_in_tab_order",focused('[aria-label="App-instance API route observations"]'))
                                page.keyboard.press("Tab")
                                check("operations_native_histogram_reachable",focused("#operations-histogram summary"))
                                page.keyboard.press("Space")
                                check("operations_histogram_opens_by_keyboard",page.locator("#operations-histogram").evaluate("n=>n.open"))
                                page.keyboard.press("Tab")
                                check("operations_histogram_region_reachable",focused('[aria-label="API header-latency histogram"]'))
                                check("operations_header_buckets_rendered",page.locator("#operations-buckets tr").count()==9)
                                check("operations_keyboard_no_overflow",page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
                                check("operations_keyboard_no_script_errors",not errors)
                            if snapshots:
                                page.locator('.workspace-shortcuts a[href="#offline-cloud"]').focus()
                                page.keyboard.press("Enter")
                                check("snapshot_shortcut_moves_focus",focused("#offline-cloud"))
                                page.keyboard.press("Tab")
                                check("snapshot_keyboard_reaches_refresh",focused("#snapshot-refresh"))
                                page.keyboard.press("Enter")
                                page.wait_for_function("!document.getElementById('snapshot-demo').disabled")
                                page.keyboard.press("Tab")
                                check("snapshot_catalog_reached_by_tab",focused("#snapshot-catalog"))
                                with page.expect_download() as download_event:
                                    page.keyboard.press("Space")
                                downloaded=json.loads(download_event.value.path().read_text(encoding="utf-8"))
                                check("snapshot_keyboard_catalog_is_generated",downloaded.get("classification")=="generated_cloud_comparison_catalog" and len(downloaded.get("expected_resources",[]))==6)
                                page.keyboard.press("Tab")
                                check("snapshot_example_download_reachable",focused("#snapshot-example"))
                                page.keyboard.press("Tab")
                                check("snapshot_demo_reachable",focused("#snapshot-demo"))
                                page.keyboard.press("Space")
                                page.wait_for_function("!document.getElementById('snapshot-export').disabled")
                                check("snapshot_result_heading_receives_keyboard_focus",focused("#snapshot-results-heading"))
                                page.keyboard.press("Tab")
                                check("snapshot_export_follows_result_heading",focused("#snapshot-export"))
                                with page.expect_download() as download_event:
                                    page.keyboard.press("Enter")
                                report=json.loads(download_event.value.path().read_text(encoding="utf-8"))
                                check("snapshot_keyboard_export_has_no_deletion_claim",report.get("resource_deletion_established") is False and report.get("live_connections")==0)
                                page.keyboard.press("Tab")
                                check("snapshot_provider_decisions_in_tab_order",focused('[aria-label="Offline provider snapshot decisions"]'))
                                page.keyboard.press("Tab")
                                check("snapshot_filter_in_tab_order",focused("#snapshot-provider"))
                                page.keyboard.press("ArrowDown")
                                check("snapshot_native_provider_filter",page.locator("#snapshot-provider").input_value()=="Azure" and page.locator("#snapshot-resources tr").count()==2)
                                page.keyboard.press("End")
                                check("snapshot_stale_source_unassessed",page.locator("#snapshot-provider").input_value()=="GCP" and "not assessed" in page.locator("#snapshot-resources").inner_text())
                                page.keyboard.press("Tab")
                                check("snapshot_resource_table_in_tab_order",focused('[aria-label="Generated resource comparison"]'))
                                page.locator("#snapshot-clear").focus()
                                page.keyboard.press("Space")
                                check("snapshot_keyboard_clear",page.locator("#snapshot-export").is_disabled() and page.locator("#snapshot-resources tr").count()==0 and focused("#snapshot-clear"))
                                check("snapshot_keyboard_no_overflow",page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"))
                                check("snapshot_keyboard_no_script_errors",not errors)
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
              "source_id": source_id, "selected_source_unchanged": describe_package(ROOT)["content_id"]==source_id, "delivery_workbench_covered": delivery, "operations_covered": operations, "cloud_snapshots_covered": snapshots,
              "restricted_runtime": restricted_runtime, "results": results,
              "passed": all(row["passed"] for row in results) and describe_package(ROOT)["content_id"]==source_id}
    (output / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report), flush=True)
    return report["passed"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-path", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory; existing output is never overwritten")
    parser.add_argument("--restricted-runtime", action="store_true", help="Disable the sandbox only in an isolated restricted test environment")
    parser.add_argument("--enterprise-delivery", action="store_true", help="Also exercise R01-R10 controls and async focus using browser keyboard input")
    parser.add_argument("--operations", action="store_true", help="Also replay local operations controls with keyboard input")
    parser.add_argument("--cloud-snapshots", action="store_true", help="Also replay the offline cloud snapshot controls")
    args = parser.parse_args()
    return 0 if run(args.browser_path, args.output_dir, args.restricted_runtime, args.enterprise_delivery, args.operations, args.cloud_snapshots) else 1


if __name__ == "__main__":
    raise SystemExit(main())
