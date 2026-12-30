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


def verify_capability_evidence(page, expect, check, width, origin, output, screenshots):
    """Revision-bound records, local filters and controlled read failures."""
    root = page.locator("#capability-evidence")
    page.locator('.workspace-shortcuts a[href="#capability-evidence"]').click()
    expect(page.locator("#capability-heading")).to_be_focused()
    expect(page.locator("#workspace-location")).to_have_text("Capability evidence & remaining work")
    assert page.evaluate("document.getElementById('capability-heading').getBoundingClientRect().top >= document.querySelector('.topbar').getBoundingClientRect().bottom")
    expect(root).to_have_attribute("data-state", "ready")
    rows = page.locator("#capability-rows tr[data-capability-id]")
    expect(rows).to_have_count(10)
    expect(page.locator("#capability-record")).to_contain_text("2026-12-30")
    expect(root).to_contain_text("dadb84c3a372e716aca06b92f1ae2d9c0ea403b1")
    expect(page.locator('[data-capability-id="release-gate"] .capability-badge')).to_have_text("Blocked")
    expect(page.locator('[data-capability-id="ai"] .capability-badge')).to_have_text("Simulated")
    check(f"{width}_capability_evidence_scoped_and_revision_bound", True)
    reads = []
    def observe(request):
        if request.url.endswith("/api/implementation-status"): reads.append(request.url)
    page.on("request", observe)
    page.locator("#capability-filter").select_option("blocked")
    expect(rows).to_have_count(1)
    page.locator("#capability-search").fill("no-matching-capability-xyz")
    expect(rows).to_have_count(0)
    expect(page.locator("#capability-rows")).to_contain_text("No matching capabilities")
    page.locator("#capability-reset").click()
    expect(rows).to_have_count(10)
    expect(page.locator("#capability-search")).to_be_focused()
    check(f"{width}_capability_filters_are_local_and_resettable", not reads)
    page.remove_listener("request", observe)
    geometry = page.evaluate("""()=>{
      const root=document.getElementById('capability-evidence'),wrap=root.querySelector('.table-wrap');
      return {pageWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,
        tableWidth:wrap.scrollWidth,containerWidth:wrap.clientWidth,
        outside:[...document.querySelectorAll('.topbar, .topbar>*')].map(n=>({tag:n.className,right:n.getBoundingClientRect().right,width:n.getBoundingClientRect().width}))};
    }""")
    assert geometry["pageWidth"]<=geometry["viewportWidth"]+1, json.dumps(geometry)
    check(f"{width}_capability_table_overflow_contained", geometry["tableWidth"]>=geometry["containerWidth"])
    if width in (1440,390):
        page.locator("#capability-heading").scroll_into_view_if_needed()
        name=f"capability-evidence-{width}.png"
        page.screenshot(path=str(output/name), animations="disabled");screenshots.append(name)
    def fail(route):route.fulfill(status=503, content_type="application/json", body="{}")
    page.route("**/api/implementation-status", fail, times=1)
    page.locator("#capability-refresh").click()
    expect(root).to_have_attribute("data-state", "unavailable")
    expect(rows).to_have_count(0)
    expect(page.locator("#capability-search")).to_be_disabled()
    expect(page.locator("#capability-refresh")).to_be_enabled()
    page.unroute("**/api/implementation-status", fail)
    check(f"{width}_capability_failed_read_clears_stale_claims", True)
    page.locator("#capability-refresh").click()
    expect(root).to_have_attribute("data-state", "ready");expect(rows).to_have_count(10)
    check(f"{width}_capability_retry_restores_records", True)
    held=[]
    def hold(route):held.append(route)
    page.route("**/api/implementation-status", hold, times=1)
    with page.expect_request("**/api/implementation-status"):
        page.locator("#capability-refresh").click()
    expect(root).to_have_attribute("data-state", "loading")
    expect(rows).to_have_count(0)
    page.locator("#environment-refresh").click()
    expect(root).to_have_attribute("data-state", "ready");expect(rows).to_have_count(10)
    with page.expect_response("**/api/implementation-status") as old_response:
        held[0].fulfill(status=503, content_type="application/json", body="{}")
    old_response.value.finished()
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    page.unroute("**/api/implementation-status", hold)
    # Flush the older fetch through a subsequent real request/response cycle.
    page.wait_for_function("document.getElementById('capability-refresh').disabled===false")
    expect(root).to_have_attribute("data-state", "ready");expect(rows).to_have_count(10)
    check(f"{width}_capability_older_failure_cannot_erase_newer_read", True)


def verify_evidence_review(page, expect, check, width, origin, output, screenshots):
    """Actual generated evidence -> preserved draft -> interrupted reply -> safe retry."""
    def navigate(target):
        if width <= 850 and not page.locator("#workspace-navigation").is_visible():
            page.locator("#navigation-toggle").click()
        page.locator(f'nav a[href="#{target}"]').click()

    navigate("inventory")
    expect(page.locator("#inventory")).to_have_attribute("data-state", "ready")
    expect(page.locator("#events tr")).to_have_count(3)
    expect(page.locator("#events tr").first).to_contain_text("EVT-DEMO-02")
    page.locator("#evidence-sort").select_option("oldest")
    expect(page.locator("#events tr").first).to_contain_text("EVT-DEMO-03")
    page.locator("#evidence-sort").select_option("event")
    expect(page.locator("#events tr").first).to_contain_text("EVT-DEMO-01")
    check(f"{width}_evidence_ordering", True)
    page.locator("#category-filter").select_option("compliance-review")
    page.locator("#evidence-search").fill("fixture-euc")
    expect(page.locator("#event-count")).to_have_text("1 of 3 generated events")
    page.locator("#evidence-search").fill("no-matching-evidence")
    expect(page.locator("#events")).to_contain_text("No matching evidence")
    expect(page.locator("#inventory")).to_have_attribute("data-state", "ready")
    page.locator("#evidence-reset").click()
    expect(page.locator("#evidence-search")).to_be_focused()
    expect(page.locator("#evidence-search")).to_have_value("")
    expect(page.locator("#category-filter")).to_have_value("")
    expect(page.locator("#event-count")).to_have_text("3 of 3 generated events")
    expect(page.locator("#evidence-reset")).to_be_disabled()
    check(f"{width}_filter_empty_and_reset", True)
    page.locator("#evidence-sort").select_option("newest")
    page.locator("#evidence-search").fill("fixture-euc")
    expect(page.locator("#events tr")).to_have_count(1)
    if width in (1440,390):
        name=f"evidence-inventory-{width}.png"
        page.screenshot(path=str(output/name), animations="disabled")
        screenshots.append(name)
    page.get_by_role("button", name="Select evidence EVT-DEMO-02", exact=True).click()
    expect(page.locator("#note")).to_be_focused()
    expect(page.locator("#event-select")).to_have_value("EVT-DEMO-02")
    expect(page.locator("#evidence-context")).to_contain_text("EUC-DEMO-01")
    expect(page.locator("#evidence-context")).to_contain_text("fixture-euc")
    note=f"Generated evidence review draft at {width}px."
    page.locator("#note").fill(note)
    expect(page.locator("#note-count")).to_have_text(f"{len(note)} / 500")
    page.locator("#event-select").select_option("EVT-DEMO-01")
    expect(page.locator("#evidence-context")).to_contain_text("fixture-cloud")
    expect(page.locator("#note")).to_have_value(note)
    page.locator("#event-select").select_option("EVT-DEMO-02")
    check(f"{width}_selected_provenance_preserves_draft", True)
    if width in (1440,390):
        name=f"evidence-context-{width}.png"
        # Heading and selected source card, rather than a distant page offset.
        page.locator("#cases").evaluate("node=>node.scrollIntoView({block:'start'})")
        page.screenshot(path=str(output/name), animations="disabled")
        screenshots.append(name)
    held=[]
    def hold_inventory(route): held.append(route)
    page.route("**/api/inventory", hold_inventory)
    with page.expect_request("**/api/inventory"):
        page.locator("#refresh").click()
    expect(page.locator("#inventory")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#case-create")).to_be_disabled()
    expect(page.locator("#note")).to_have_value(note)
    check(f"{width}_loading_preserves_draft_and_pauses_action", True)
    assert len(held)==1
    held[0].fulfill(status=503, content_type="application/json", body='{"detail":"Controlled fixture outage"}')
    expect(page.locator("#inventory")).to_have_attribute("data-state", "stale")
    expect(page.locator("#hero-status")).to_have_attribute("data-state","unavailable")
    expect(page.locator("#hero-assets")).to_have_text("—")
    check(f"{width}_hero_status_clears_unavailable_counts",True)
    expect(page.locator("#evidence-state")).to_contain_text("last loaded")
    expect(page.locator("#case-create")).to_be_disabled()
    expect(page.locator("#note")).to_have_value(note)
    expect(page.locator("#event-select")).to_have_value("EVT-DEMO-02")
    expect(page.locator("#evidence-search")).to_have_value("fixture-euc")
    expect(page.locator("#events button")).to_be_disabled()
    keys=[]
    def capture_key(request):
        if request.method=="POST" and request.url==origin+"/api/cases":
            keys.append(request.headers.get("idempotency-key"))
    page.on("request", capture_key)
    page.locator("#case-form").dispatch_event("submit", {"bubbles":True,"cancelable":True})
    expect(page.locator("#feedback")).to_contain_text("Refresh evidence successfully")
    check(f"{width}_stale_submit_sends_no_request", not keys)
    page.unroute("**/api/inventory", hold_inventory)
    page.locator("#refresh").click()
    expect(page.locator("#inventory")).to_have_attribute("data-state", "ready")
    expect(page.locator("#case-create")).to_be_enabled()
    expect(page.locator("#note")).to_have_value(note)
    expect(page.locator("#event-select")).to_have_value("EVT-DEMO-02")
    check(f"{width}_retry_restores_selection_and_draft", True)
    before=len(page.request.get(origin+"/api/cases").json()["cases"])
    accepted=[]
    def interrupt_reply(route):
        response=route.fetch()
        accepted.append(response.status==201)
        route.fulfill(status=502, content_type="application/json", body='{"detail":"Controlled interrupted reply"}')
    page.route("**/api/cases", interrupt_reply, times=1)
    page.locator("#case-create").click()
    expect(page.locator("#feedback")).to_contain_text("retry this unchanged form")
    expect(page.locator("#note")).to_have_value(note)
    expect(page.locator("#case-create")).to_be_enabled()
    check(f"{width}_interrupted_reply_keeps_retry_state", accepted==[True])
    page.locator("#case-create").click()
    expect(page.locator("#feedback")).to_contain_text("Synthetic case recorded")
    expect(page.locator("#case-create")).to_be_enabled()
    expect(page.locator("#note")).to_have_value("")
    expect(page.locator("#note-count")).to_have_text("0 / 500")
    after=len(page.request.get(origin+"/api/cases").json()["cases"])
    check(f"{width}_unchanged_retry_creates_one_case", after==before+1 and len(keys)==2 and bool(keys[0]) and keys[0]==keys[1])
    page.remove_listener("request", capture_key)
    if width==390:
        extra=page.context.new_page()
        try:
            def unavailable(route): route.fulfill(status=503,content_type="application/json",body='{"detail":"Controlled initial outage"}')
            extra.route("**/api/inventory", unavailable)
            extra.goto(origin+"/")
            expect(extra.locator("#inventory")).to_have_attribute("data-state", "unavailable")
            expect(extra.locator("#events")).to_contain_text("Evidence unavailable")
            expect(extra.locator("#event-count")).to_have_text("No current evidence result.")
            expect(extra.locator("#case-create")).to_be_disabled()
            extra.unroute("**/api/inventory", unavailable)
            def empty(route):
                response=route.fetch();data=response.json();data["events"]=[];data["intake_counts"]["accepted"]=0
                route.fulfill(status=200,content_type="application/json",body=json.dumps(data))
            extra.route("**/api/inventory", empty)
            extra.locator("#refresh").click()
            expect(extra.locator("#inventory")).to_have_attribute("data-state", "ready")
            expect(extra.locator("#events")).to_contain_text("No generated evidence")
            expect(extra.locator("#event-count")).to_have_text("0 of 0 generated events")
            expect(extra.locator("#case-create")).to_be_disabled()
            check("unavailable_and_loaded_empty_are_distinct", True)
        finally:
            extra.close()


def verify_concurrent_case_draft(page, expect, check, width, origin, output, screenshots):
    """A successful request must not clear edits made after it was submitted."""
    if width <= 850 and not page.locator("#workspace-navigation").is_visible():
        page.locator("#navigation-toggle").click()
    page.locator('nav a[href="#cases"]').click()
    for changed in ("note", "event"):
        original=f"Submitted generated note {changed} at {width}px."
        newer=f"New unfinished note at {width}px."
        page.locator("#event-select").select_option("EVT-DEMO-02")
        page.locator("#note").fill(original)
        before=page.request.get(origin+"/api/cases").json()["cases"]
        before_ids={case["id"] for case in before}
        held=[]
        def hold_case(route): held.append(route)
        page.route("**/api/cases", hold_case, times=1)
        page.locator("#case-create").click()
        expect(page.locator("#case-create")).to_be_disabled()
        expect(page.locator("#case-create")).to_have_attribute("aria-busy", "true")
        expect(page.locator("#case-submitted")).to_have_attribute("data-state", "pending")
        expect(page.locator("#note")).to_be_editable()
        expect(page.locator("#event-select")).to_be_enabled()
        assert len(held)==1
        if changed=="note":
            page.locator("#note").fill(newer)
            expected_note,expected_event=newer,"EVT-DEMO-02"
        else:
            page.locator("#event-select").select_option("EVT-DEMO-01")
            expected_note,expected_event=original,"EVT-DEMO-01"
        response=held[0].fetch()
        assert response.status==201
        held[0].fulfill(response=response)
        expect(page.locator("#case-create")).to_be_enabled()
        expect(page.locator("#note")).to_have_value(expected_note)
        expect(page.locator("#event-select")).to_have_value(expected_event)
        expect(page.locator("#note-count")).to_have_text(f"{len(expected_note)} / 500")
        expect(page.locator("#feedback")).to_contain_text("Your newer draft has been kept")
        expect(page.locator("#case-submitted")).to_have_attribute("data-state", "recorded")
        expect(page.locator("#case-submitted-event")).to_have_text("EVT-DEMO-02")
        expect(page.locator("#case-submitted-note")).to_have_text(original)
        expect(page.locator("#case-create")).to_have_attribute("aria-busy", "false")
        if changed=="note" and width in (1440,390):
            page.locator("#case-submitted").evaluate("node=>node.open=true")
            page.locator("#note").evaluate("node=>node.scrollIntoView({block:'center'})")
            name=f"preserved-case-draft-{width}.png"
            page.screenshot(path=str(output/name), animations="disabled")
            screenshots.append(name)
        after=page.request.get(origin+"/api/cases").json()["cases"]
        created=[case for case in after if case["id"] not in before_ids]
        check(f"{width}_inflight_{changed}_edit_survives_success", len(created)==1 and created[0]["event_id"]=="EVT-DEMO-02" and created[0]["note"]==original)
    if width==390:
        original="Submitted generated note before an interrupted response."
        newer="Newer draft retained while the prior result is unknown."
        page.locator("#event-select").select_option("EVT-DEMO-02")
        page.locator("#note").fill(original)
        before=len(page.request.get(origin+"/api/cases").json()["cases"])
        keys=[]
        def capture_key(request):
            if request.method=="POST" and request.url==origin+"/api/cases":
                keys.append(request.headers.get("idempotency-key"))
        page.on("request", capture_key)
        held=[]
        def hold_changed_case(route): held.append(route)
        page.route("**/api/cases", hold_changed_case, times=1)
        page.locator("#case-create").click()
        expect(page.locator("#case-create")).to_be_disabled()
        page.locator("#note").fill(newer)
        page.locator("#event-select").select_option("EVT-DEMO-01")
        response=held[0].fetch()
        assert response.status==201
        held[0].fulfill(status=502,content_type="application/json",body='{"detail":"Controlled lost response after concurrent edit"}')
        expect(page.locator("#case-create")).to_be_enabled()
        expect(page.locator("#case-submitted")).to_have_attribute("data-state", "unconfirmed")
        expect(page.locator("#note")).to_have_value(newer)
        expect(page.locator("#event-select")).to_have_value("EVT-DEMO-01")
        expect(page.locator("#feedback")).to_contain_text("Your newer draft is preserved")
        expect(page.locator("#case-submitted-note")).to_have_text(original)
        check("edited_draft_survives_unconfirmed_response", True)
        # Explicitly reconstruct the original request from the read-only snapshot.
        page.locator("#event-select").select_option(page.locator("#case-submitted-event").inner_text())
        page.locator("#note").fill(page.locator("#case-submitted-note").inner_text())
        page.locator("#case-create").click()
        expect(page.locator("#feedback")).to_contain_text("Synthetic case recorded")
        expect(page.locator("#case-create")).to_be_enabled()
        expect(page.locator("#note")).to_have_value("")
        after=len(page.request.get(origin+"/api/cases").json()["cases"])
        check("restored_original_retries_without_duplicate", after==before+1 and len(keys)==2 and bool(keys[0]) and keys[0]==keys[1])
        page.remove_listener("request",capture_key)


def verify_review_rationale_refresh(page, expect, check, width, origin, output, screenshots):
    """Real generated review records; no external actors or authorization claims."""
    def go(target):
        if width<=850 and not page.locator("#workspace-navigation").is_visible():page.locator("#navigation-toggle").click()
        page.locator(f'nav a[href="#{target}"]').click()
    def create_case(suffix):
        r=page.request.post(origin+"/api/cases",data={"event_id":"EVT-DEMO-02","note":f"Generated reviewer buffer {suffix} at {width}px"})
        assert r.status==201
        return r.json()["id"]
    case,other=create_case("A"),create_case("B")
    draft=page.request.post(origin+f"/api/cases/{case}/drafts",data={})
    assert draft.status==201 and draft.json()["state"]=="PENDING_DEMO"
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled()
    go("cases")
    a=page.locator(f'.review-editor[data-review-key="case:{case}"]')
    b=page.locator(f'.review-editor[data-review-key="case:{other}"]')
    d1=page.locator(f'.review-editor[data-review-key="draft:{case}:1"]')
    va,vb,vd=f"Case A unsent rationale {width}px",f"Case B independent rationale {width}px",f"Draft revision one rationale {width}px"
    a.locator("input").fill(va);b.locator("input").fill(vb)
    go("assistant");d1.locator("input").fill(vd)
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled()
    expect(a.locator("input")).to_have_value(va);expect(b.locator("input")).to_have_value(vb);expect(d1.locator("input")).to_have_value(vd)
    check(f"{width}_case_and_draft_rationales_survive_refresh", True)
    d1.locator("input").focus();d1.locator("input").evaluate("node=>node.setSelectionRange(3,8)")
    page.evaluate("document.getElementById('refresh').click()")
    expect(page.locator("#refresh")).to_be_enabled();expect(d1.locator("input")).to_be_focused()
    check(f"{width}_review_focus_and_caret_restored", d1.locator("input").evaluate("node=>[node.selectionStart,node.selectionEnd]")==[3,8])
    held_read=[]
    def hold_read(route):held_read.append(route)
    page.route("**/api/inventory",hold_read,times=1)
    with page.expect_request("**/api/inventory"):page.evaluate("document.getElementById('refresh').click()")
    expect(page.locator("#inventory")).to_have_attribute("aria-busy","true")
    page.locator("#note").focus()
    held_read[0].fulfill(response=held_read[0].fetch())
    expect(page.locator("#refresh")).to_be_enabled();expect(page.locator("#note")).to_be_focused()
    page.unroute("**/api/inventory",hold_read)
    check(f"{width}_review_refresh_does_not_steal_moved_focus",True)
    go("cases")
    creation_status=page.locator("#feedback").inner_text()
    calls=[]
    def capture_review(request):
        if request.method=="POST" and (request.url.endswith("/demo-review") or request.url.endswith("/review")):calls.append(request.url)
    page.on("request",capture_review)
    case_path=origin+f"/api/cases/{case}/demo-review"
    # Keep the failed write at the transport adapter so only the report route
    # is paused by Chrome. Successful decisions below still use the real API.
    page.evaluate("""path=>{
      const state={original:window.securecloudRequest,attempts:0,resolvers:[]};
      window.__reviewFailure=state;
      window.securecloudRequest=(url,options={})=>{
        if(url===path&&options.method==='POST'){
          state.attempts++;return new Promise(resolve=>state.resolvers.push(resolve));
        }
        return state.original(url,options);
      };
      state.finish=()=>state.resolvers.forEach(resolve=>resolve(new Response('{}',{status:503,headers:{'Content-Type':'application/json'}})));
    }""", f"/api/cases/{case}/demo-review")
    a.get_by_role("button",name="Approve demo",exact=True).click()
    expect(a).to_have_attribute("aria-busy","true");expect(a.locator("input")).not_to_be_editable()
    expect(a.get_by_role("button",name="Approve demo",exact=True)).to_be_disabled();expect(a.get_by_role("button",name="Return demo",exact=True)).to_be_disabled()
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled()
    expect(a.get_by_role("button",name="Return demo",exact=True)).to_be_disabled();expect(a.locator("input")).to_have_value(va)
    a.get_by_role("button",name="Return demo",exact=True).dispatch_event("click")
    expect(b.get_by_role("button",name="Approve demo",exact=True)).to_be_enabled()
    check(f"{width}_pending_case_pair_guard_survives_rerender",len(calls)==0 and page.evaluate("window.__reviewFailure.attempts")==1)
    # An older read completing after the failed decision must not unlock retry.
    late_reads=[]
    def hold_late_read(route):late_reads.append(route)
    page.route("**/api/inventory",hold_late_read,times=1)
    with page.expect_request("**/api/inventory"):page.locator("#refresh").click()
    expect(page.locator("#inventory")).to_have_attribute("aria-busy","true")
    page.evaluate("""()=>{window.__reviewFailure.finish();window.securecloudRequest=window.__reviewFailure.original;}""")
    expect(a.get_by_role("status")).to_contain_text("unconfirmed")
    expect(page.locator("#case-review-feedback")).to_contain_text(case)
    expect(page.locator("#feedback")).to_have_text(creation_status)
    check(f"{width}_review_feedback_is_separate_from_case_creation",True)
    assert len(late_reads)==1
    late=late_reads[0]
    late.fulfill(response=late.fetch())
    expect(page.locator("#refresh")).to_be_enabled()
    expect(a.get_by_role("button",name="Approve demo",exact=True)).to_be_disabled();expect(a.get_by_role("button",name="Return demo",exact=True)).to_be_disabled()
    expect(a.locator("input")).to_have_value(va)
    check(f"{width}_older_read_cannot_unlock_uncertain_review",True)
    if width==1440:
        a.scroll_into_view_if_needed();name="review-rationale-1440.png";page.screenshot(path=str(output/name),animations="disabled");screenshots.append(name)
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled()
    expect(a.get_by_role("button",name="Approve demo",exact=True)).to_be_enabled()
    expect(a.locator("input")).to_have_value(va);expect(b.locator("input")).to_have_value(vb);expect(d1.locator("input")).to_have_value(vd)
    check(f"{width}_fresh_read_restores_review_retry",True)
    a.get_by_role("button",name="Approve demo",exact=True).click()
    expect(a).to_have_count(0);expect(page.locator("#refresh")).to_be_enabled()
    expect(b.locator("input")).to_have_value(vb)
    data=page.request.get(origin+"/api/cases").json()
    decisions=[h for h in data["history"] if h["case_id"]==case and h["kind"]=="demo_review"]
    check(f"{width}_case_decision_persists_once",len(decisions)==1 and decisions[0]["detail"]==va)
    revision=page.request.post(origin+f"/api/cases/{case}/drafts",data={});assert revision.status==201 and revision.json()["revision"]==2
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled();go("assistant")
    d2=page.locator(f'.review-editor[data-review-key="draft:{case}:2"]')
    expect(d1).to_have_count(0);expect(d2.locator("input")).to_have_value("")
    expect(b.locator("input")).to_have_value(vb)
    check(f"{width}_new_draft_revision_gets_no_old_rationale",True)
    vd2=f"Revision two generated decision rationale {width}px";d2.locator("input").fill(vd2)
    if width==390:
        d2.scroll_into_view_if_needed();name="review-rationale-390.png";page.screenshot(path=str(output/name),animations="disabled");screenshots.append(name)
    held_draft=[]
    def hold_draft(route):held_draft.append(route)
    page.route(origin+f"/api/cases/{case}/drafts/2/review",hold_draft,times=1)
    d2.get_by_role("button",name="Accept demo draft",exact=True).click()
    expect(d2.get_by_role("button",name="Return demo draft",exact=True)).to_be_disabled()
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled()
    expect(d2.get_by_role("button",name="Accept demo draft",exact=True)).to_be_disabled();expect(d2.locator("input")).not_to_be_editable()
    d2.get_by_role("button",name="Return demo draft",exact=True).dispatch_event("click")
    check(f"{width}_pending_draft_pair_guard_survives_rerender",len(calls)==2)
    held_draft[0].fulfill(response=held_draft[0].fetch())
    expect(d2).to_have_count(0);expect(page.locator("#refresh")).to_be_enabled()
    drafts=page.request.get(origin+"/api/drafts").json()["decisions"]
    final=[d for d in drafts if d["case_id"]==case and d["revision"]==2]
    check(f"{width}_draft_decision_persists_once",len(final)==1 and final[0]["decision"]=="accepted_demo" and final[0]["rationale"]==vd2)
    go("cases");b.locator("input").fill("   ");b.get_by_role("button",name="Approve demo",exact=True).click()
    expect(b.locator("input")).to_be_focused();expect(b.get_by_role("status")).to_contain_text("Enter a fictional rationale")
    check(f"{width}_blank_review_sends_no_request",len(calls)==2)
    b.locator("input").fill(vb)
    layout=page.evaluate("""()=>{const w=document.documentElement.clientWidth;return document.documentElement.scrollWidth<=w+1&&[...document.querySelectorAll('.review-editor')].every(n=>{const r=n.getBoundingClientRect();return r.left>=-1&&r.right<=w+1;});}""")
    check(f"{width}_review_editor_geometry",layout)
    page.remove_listener("request",capture_review)
    if width==390:
        b.locator("input").focus()
        response=page.request.post(origin+f"/api/cases/{other}/demo-review",data={"decision":"returned","rationale":"Generated separate API state change"})
        assert response.status==200
        page.evaluate("document.getElementById('refresh').click()")
        expect(page.locator("#refresh")).to_be_enabled();expect(b).to_have_count(0)
        summary=page.locator(f'[data-review-record="case:{other}"] strong').first
        expect(summary).to_be_focused()
        box=summary.bounding_box();bar=page.locator(".topbar").bounding_box()
        check("closed_review_editor_focus_returns_to_visible_record",box["y"]>=bar["y"]+bar["height"]-1 and box["y"]+box["height"]<=844)


def verify_review_keyboard_focus(page, expect, check, width, origin):
    """Submit through native keys; keep focus at the result or the user's new task."""
    def go(target):
        if width<=850 and not page.locator("#workspace-navigation").is_visible():
            page.locator("#navigation-toggle").click()
        page.locator(f'nav a[href="#{target}"]').click()

    def new_case(note):
        response=page.request.post(origin+"/api/cases",data={"event_id":"EVT-DEMO-02","note":note})
        assert response.status==201
        return response.json()["id"]

    case=new_case(f"Generated keyboard result focus at {width}px")
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled();go("cases")
    form=page.locator(f'.review-editor[data-review-key="case:{case}"]')
    form.locator("input").fill(f"Generated keyboard case rationale {width}px")
    form.locator("input").press("Tab")
    expect(form.get_by_role("button",name="Approve demo",exact=True)).to_be_focused()
    held=[]
    def hold_case(route):held.append(route)
    page.route(origin+f"/api/cases/{case}/demo-review",hold_case,times=1)
    page.keyboard.press("Enter");expect(form).to_have_attribute("aria-busy","true")
    expect(form.locator("input")).to_be_focused();expect(form.locator("input")).not_to_be_editable()
    check(f"{width}_pending_keyboard_review_has_readonly_focus_anchor",True)
    held[0].fulfill(response=held[0].fetch())
    expect(form).to_have_count(0);expect(page.locator("#refresh")).to_be_enabled()
    result=page.locator(f'[data-review-record="case:{case}"] strong')
    expect(result).to_be_focused()
    check(f"{width}_keyboard_case_decision_focuses_result",True)
    page.unroute(origin+f"/api/cases/{case}/demo-review",hold_case)

    draft=page.request.post(origin+f"/api/cases/{case}/drafts",data={})
    assert draft.status==201
    revision=draft.json()["revision"]
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled();go("assistant")
    key=f"draft:{case}:{revision}"
    form=page.locator(f'.review-editor[data-review-key="{key}"]')
    form.locator("input").fill(f"Generated keyboard draft rationale {width}px")
    form.locator("input").press("Tab");page.keyboard.press("Tab")
    expect(form.get_by_role("button",name="Return demo draft",exact=True)).to_be_focused()
    page.keyboard.press("Space")
    expect(form).to_have_count(0);expect(page.locator("#refresh")).to_be_enabled()
    result=page.locator(f'[data-review-record="{key}"] strong')
    expect(result).to_be_focused()
    check(f"{width}_keyboard_draft_decision_focuses_result",True)
    box=result.bounding_box();bar=page.locator(".topbar").bounding_box()
    check(f"{width}_keyboard_result_focus_is_visible",box["y"]>=bar["y"]+bar["height"]-1 and box["y"]+box["height"]<=page.viewport_size["height"])

    other=new_case(f"Generated moved-focus review at {width}px")
    page.locator("#refresh").click();expect(page.locator("#refresh")).to_be_enabled();go("cases")
    form=page.locator(f'.review-editor[data-review-key="case:{other}"]')
    form.locator("input").fill("Generated rationale with another task in progress")
    held=[]
    page.route(origin+f"/api/cases/{other}/demo-review",hold_case,times=1)
    form.locator("input").press("Tab");page.keyboard.press("Enter")
    expect(form).to_have_attribute("aria-busy","true")
    page.locator("#note").focus()
    held[0].fulfill(response=held[0].fetch())
    expect(form).to_have_count(0);expect(page.locator("#refresh")).to_be_enabled()
    expect(page.locator("#note")).to_be_focused()
    check(f"{width}_keyboard_review_completion_respects_moved_focus",True)
    page.unroute(origin+f"/api/cases/{other}/demo-review",hold_case)


def verify_short_viewports(browser, origin, expect, check, errors, result, output):
    """CSS viewport equivalents, not browser zoom or physical-device acceptance."""
    measurements=result.setdefault("short_viewport_geometry",[])
    for width,height in ((320,200),(640,400),(844,390),(1280,400)):
        context=browser.new_context(viewport={"width":width,"height":height},reduced_motion="reduce")
        context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
        page=context.new_page();page.on("pageerror",lambda error:errors.append(str(error)))
        try:
            page.goto(origin+"/");expect(page.locator("#health")).to_have_attribute("data-state","available")
            def go(target):
                if width<=850 and not page.locator("#workspace-navigation").is_visible():
                    page.locator("#navigation-toggle").click()
                page.locator(f'nav a[href="#{target}"]').press("Enter")
            def visible_focus(locator,label):
                expect(locator).to_be_focused()
                measured=locator.evaluate("""node=>{
                  const r=node.getBoundingClientRect(),bar=document.querySelector('.topbar'),b=bar.getBoundingClientRect();
                  const sticky=getComputedStyle(bar).position==='sticky';
                  const top=sticky?Math.max(0,b.bottom):0;
                  const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                  return {label:node.tagName,top:r.top,bottom:r.bottom,left:r.left,right:r.right,
                    viewportWidth:innerWidth,viewportHeight:innerHeight,headerBottom:b.bottom,sticky,
                    unobscured:r.top>=top-1&&r.bottom<=innerHeight+1&&r.left>=-1&&r.right<=innerWidth+1&&node.contains(hit)};
                }""")
                measurements.append({"width":width,"height":height,"target":label,**measured})
                if not measured["unobscured"]:
                    name=f"short-viewport-failure-{width}.png"
                    page.screenshot(path=str(output/name),animations="disabled");result["screenshots"].append(name)
                check(f"{width}x{height}_{label}_focus_unobscured",measured["unobscured"])
            for target in ("technology-standards","service-performance","inventory"):
                go(target);visible_focus(page.locator(f"#{target} h2").first,target)
            page.keyboard.press("Tab");visible_focus(page.locator("#evidence-search"),"evidence_search")
            page.locator("#evidence-search").fill("fixture-euc")
            expect(page.locator("#event-count")).to_have_text("1 of 3 generated events")
            page.locator("#evidence-reset").click();expect(page.locator("#evidence-search")).to_be_focused()
            check(f"{width}x{height}_evidence_filter_and_reset",True)
            go("cases");page.locator("#note").focus();visible_focus(page.locator("#note"),"case_note")
            if width==320:
                name="short-viewport-case-note-320.png"
                page.screenshot(path=str(output/name),animations="disabled");result["screenshots"].append(name)
            root=page.evaluate("({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})")
            check(f"{width}x{height}_no_root_horizontal_overflow",root["scroll"]<=root["client"]+1)
        finally:
            context.close()


def verify_hero_contrast(page, check, width, result, label=None):
    """Bounded authored hero palette check, not general gradient contrast scanning."""
    script=r"""()=>{
      const hero=document.querySelector('.page-lead'),style=getComputedStyle(hero);
      const rgb=value=>{
        const match=value.match(/^rgba?\(([^)]+)\)$/);
        if(!match)return null;
        const parts=match[1].split(',').map(Number);
        return parts.length>=3&&parts.every(Number.isFinite)?[...parts.slice(0,3),parts[3]??1]:null;
      };
      const base=rgb(style.backgroundColor);
      const stops=[...style.backgroundImage.matchAll(/rgba?\([^)]+\)/g)].map(m=>rgb(m[0]));
      // Only this authored radial layer: opaque lighter color fading to
      // transparent over an opaque darker base. Each RGB channel is bounded.
      const opaque=stops.filter(c=>c&&c[3]===1);
      const copy=hero.querySelector('.hero-copy').getBoundingClientRect();
      const photo=hero.querySelector('.hero-skyline'),photoRect=photo?.getBoundingClientRect();
      const photoClear=!photoRect||!photo.getClientRects().length||photoRect.left>=copy.right-1;
      const bounded=photoClear&&!!base&&base[3]===1&&style.backgroundImage.startsWith('radial-gradient(')&&
        !style.backgroundImage.includes('url(')&&opaque.length===1&&stops.length===2&&
        stops.every(c=>c&&(c[3]===0||c[3]===1))&&opaque[0].slice(0,3).every((c,i)=>c>=base[i])&&
        Number(style.opacity)===1&&style.filter==='none'&&style.backgroundBlendMode==='normal';
      const backgrounds=bounded?[base,opaque[0]]:[];
      const luminance=c=>c.slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;})
        .reduce((sum,x,i)=>sum+x*[.2126,.7152,.0722][i],0);
      const contrast=(a,b)=>(Math.max(luminance(a),luminance(b))+.05)/(Math.min(luminance(a),luminance(b))+.05);
      const selectors=['h1','h1 > span','.hero-eyebrow','.hero-copy > p','.hero-secondary','.hero-actions .button-link'];
      const samples=selectors.map(selector=>{
        const node=hero.querySelector(selector);if(!node||!node.getClientRects().length)return null;
        const css=getComputedStyle(node),color=rgb(css.color),size=parseFloat(css.fontSize),weight=parseInt(css.fontWeight)||400;
        const required=size>=24||(size>=18.6667&&weight>=700)?3:4.5;
        const own=rgb(css.backgroundColor),solid=own&&own[3]===1;
        const candidates=solid?[own]:backgrounds;
        let supported=bounded&&!!color&&color[3]===1&&(solid||color.slice(0,3).every((c,i)=>c>=opaque[0][i]));
        for(let p=node;p&&p!==hero;p=p.parentElement){
          const x=getComputedStyle(p),bg=rgb(x.backgroundColor);
          if(Number(x.opacity)!==1||x.filter!=='none'||x.mixBlendMode!=='normal'||x.backgroundImage!=='none'||!bg||!(bg[3]===0||(p===node&&solid)))supported=false;
        }
        const endpointRatios=bounded&&color&&color[3]===1?candidates.map(bg=>contrast(color,bg)):[];
        const minimum=supported?Math.min(...endpointRatios):null;
        return {selector,color:css.color,fontSize:size,fontWeight:weight,required,supported,endpointRatios,
          minimumRatio:minimum,passed:supported&&minimum>=required};
      }).filter(Boolean);
      return {bounded,photoClear,background:style.backgroundColor,gradient:style.backgroundImage,samples};
    }"""
    measured=page.evaluate(script)
    result.setdefault("hero_contrast",[]).append({"width":width,"scenario":label or "normal",**measured})
    tag=label or str(width)
    check(f"{tag}_authored_hero_palette_supported",measured["bounded"])
    check(f"{tag}_hero_text_contrast",len(measured["samples"])==6 and all(s["passed"] for s in measured["samples"]))

    if width==1440:
        heading=page.locator(".page-lead h1")
        previous=heading.get_attribute("style")
        try:
            heading.evaluate("node=>node.style.color='rgb(19,47,48)'")
            negative=page.evaluate(script)
            check("hero_guard_rejects_controlled_dark_text",not next(x["passed"] for x in negative["samples"] if x["selector"]=="h1"))
            heading.evaluate("node=>{node.style.color='white';node.style.opacity='.5';}")
            negative=page.evaluate(script)
            check("hero_guard_rejects_unsupported_text_opacity",not next(x["passed"] for x in negative["samples"] if x["selector"]=="h1"))
        finally:
            heading.evaluate("(node,old)=>old===null?node.removeAttribute('style'):node.setAttribute('style',old)",previous)
        hero=page.locator(".page-lead");previous=hero.get_attribute("style")
        try:
            hero.evaluate("node=>node.style.backgroundImage='linear-gradient(white,black)'")
            check("hero_guard_rejects_unmodelled_background",not page.evaluate(script)["bounded"])
        finally:
            hero.evaluate("(node,old)=>old===null?node.removeAttribute('style'):node.setAttribute('style',old)",previous)
        check("hero_guard_restores_authored_palette",page.evaluate(script)==measured)


def capture_reference_layout(browser, origin, expect, check, errors, result, output):
    """Genuine captures at the uploaded reference width and a mobile detail view."""
    result["reference_capture_viewports"]=[[1920,934],[390,1300]]
    for width,height,name in ((1920,934,"reference-desktop-1920.png"),(390,1300,"reference-mobile-390.png")):
        context=browser.new_context(viewport={"width":width,"height":height},reduced_motion="reduce")
        context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
        page=context.new_page();page.on("pageerror",lambda error:errors.append(str(error)))
        try:
            page.goto(origin+"/");expect(page.locator("#health")).to_have_attribute("data-state","available")
            expect(page.locator("#hero-status")).to_have_attribute("data-state","ready")
            verify_hero_contrast(page,check,width,result,label=f"reference_{width}x{height}")
            check(f"{width}x{height}_reference_capture_no_overflow",page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
            page.screenshot(path=str(output/name),animations="disabled");result["screenshots"].append(name)
        finally:
            context.close()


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
                        capture_reference_layout(browser,origin,expect,check,errors,result,output)
                        verify_short_viewports(browser,origin,expect,check,errors,result,output)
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
                                verify_hero_contrast(page,check,width,result)
                                expect(page.locator(".hero-skyline")).to_have_js_property("complete",True)
                                check(f"{width}_local_reference_photo_loaded",page.locator(".hero-skyline").evaluate("node=>node.naturalWidth>0"))
                                expect(page.locator("#hero-assets")).to_have_text("3")
                                expect(page.locator("#hero-events")).to_have_text("3")
                                expected_open=page.request.get(origin+"/api/report").json()["case_counts"]["IN_REVIEW"]
                                expect(page.locator("#hero-cases")).to_have_text(str(expected_open))
                                expect(page.locator("#hero-status")).to_have_attribute("data-state","ready")
                                expect(page.locator(".portfolio-tour li")).to_have_count(4)
                                check(f"{width}_reference_status_card_uses_actual_fixture_counts",True)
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
                                verify_capability_evidence(page, expect, check, width, origin, output, screenshots)
                                verify_evidence_review(page, expect, check, width, origin, output, screenshots)
                                verify_concurrent_case_draft(page, expect, check, width, origin, output, screenshots)
                                verify_review_rationale_refresh(page, expect, check, width, origin, output, screenshots)
                                verify_review_keyboard_focus(page, expect, check, width, origin)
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
