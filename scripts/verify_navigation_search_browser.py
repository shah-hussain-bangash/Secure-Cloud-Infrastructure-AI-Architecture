"""Sampled navigation search browser acceptance on isolated fictional data.

Uses installed Edge/Chrome and measured same-origin CSS frames. This runner
dispatches programmatic DOM events and samples geometry. It never uses a normal browser profile.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import uvicorn
from scripts.capture_portfolio import browser_executable
from scripts.capture_current_portfolio import png_dimensions
from securecloud.app import create_app

VIEWS = {"desktop": 1440, "tablet": 768, "narrow": 390}
HEIGHT = 844
OUTER = (1600, 950)

PROBE = r"""
const config=__CONFIG__,frame=document.getElementById("probe");
let started=false;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(fn){
  for(let i=0;i<100;i++){if(fn())return;await pause(100);}
  throw Error("Timed out waiting for local module search state");
}
async function run(){
  if(started)return;
  const w=frame.contentWindow,d=frame.contentDocument;
  if(!d||d.readyState!=="complete"||!d.querySelector("#navigation-search"))return;
  started=true;
  const checks={},details={};
  const check=(name,value)=>{checks[name]=Boolean(value);};
  const el=id=>d.getElementById(id), nav=el("workspace-navigation"), input=el("navigation-search"),clear=el("navigation-search-clear"),toggle=el("navigation-toggle"),status=el("navigation-search-status");
  const links=()=>Array.from(nav.querySelectorAll(".nav-group a"));
  const visible=()=>links().filter(a=>!a.hidden).map(a=>a.getAttribute("href"));
  const groups=()=>Array.from(nav.querySelectorAll(".nav-group"));
  const search=value=>{input.value=value;input.dispatchEvent(new w.Event("input",{bubbles:true}));};
  const key=value=>input.dispatchEvent(new w.KeyboardEvent("keydown",{key:value,bubbles:true,cancelable:true}));
  const open=()=>{if(nav.hidden)toggle.click();};
  const compact=config.width<=850;
  try{
    await until(()=>el("health").dataset.state==="available"&&!el("navigation-search-panel").hidden);
    frame.focus();open();
    check("all_modules",links().length===29&&visible().length===29&&status.textContent==="29 modules"&&clear.disabled);
    search("PHYSICAL security");check("alias_case",visible().join()==="#service-lifecycle"&&status.textContent==="1 of 29 modules");
    check("hide_empty_groups",groups().filter(g=>!g.hidden).length===1&&groups().filter(g=>g.hidden).every(g=>w.getComputedStyle(g).display==="none"));
    search("technical-debt");check("multi_token",visible().join()==="#technology-standards");
    search("no-such-module");check("empty_result",visible().length===0&&status.textContent.includes("No matching modules")&&groups().every(g=>g.hidden));
    clear.click();check("clear_and_focus",visible().length===29&&d.activeElement===input);
    search("architecture");const before=w.location.hash;key("Enter");check("ambiguous_enter",visible().length>1&&w.location.hash===before);
    search("technical debt");key("Enter");
    await until(()=>w.location.hash==="#technology-standards"&&d.activeElement===el("technology-standards").querySelector("h2"));
    check("unique_enter_destination",w.location.hash==="#technology-standards");
    check("compact_navigation_behavior",compact?nav.hidden:!nav.hidden);
    open();input.focus();key("Escape");check("escape_clears_query",input.value===""&&visible().length===29&&!nav.hidden&&d.activeElement===input);
    key("Escape");check("second_escape",compact?nav.hidden&&!toggle.hidden:!nav.hidden);
    open();search("architecture");
    el("navigation-search-panel").scrollIntoView({block:"start"});
    await pause(200);
    const nodes=[el("navigation-search-panel"),input,clear,status,...groups().filter(g=>!g.hidden),...links().filter(a=>!a.hidden)];
    const client=d.documentElement.clientWidth,scroll=d.documentElement.scrollWidth;
    const outside=nodes.filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.left< -1||r.right>client+1);}).map(e=>e.id||e.className||e.getAttribute("href"));
    details.viewport=[w.innerWidth,w.innerHeight];details.client_width=client;details.scroll_width=scroll;details.outside_elements=outside;details.checked_elements=nodes.length;details.visible_links=visible();
    check("measured_layout",w.innerWidth===config.width&&w.innerHeight===844&&scroll<=client+1&&outside.length===0);
  }catch(error){details.error=String(error);}
  const result={view:config.view,checks,details,passed:Object.keys(checks).length===12&&Object.values(checks).every(Boolean)&&!details.error};
  await fetch("/__navigation_search_result",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(result)});
}
frame.addEventListener("load",run);setInterval(run,100);
"""

def probe_html(view):
    width = VIEWS[view]
    config = json.dumps({"view": view, "width": width})
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Local navigation-search acceptance</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#dfe7ed;display:flex;justify-content:center;padding-top:24px}}iframe{{border:0;flex:none;background:white}}</style>
<iframe id="probe" title="Local synthetic workspace" width="{width}" height="{HEIGHT}" src="/"></iframe>
<script>{PROBE.replace('__CONFIG__',config)}</script></html>"""

def run():
    browser = browser_executable()
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("navigation-search-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    with TemporaryDirectory(prefix="securecloud-navigation-search-browser-") as temp, socket.socket() as listener:
        root = Path(temp)
        wrapper = FastAPI()
        @wrapper.get("/__navigation_search/{view}", response_class=HTMLResponse)
        def render(view: str):
            if view not in VIEWS:
                return HTMLResponse("Unknown view", status_code=404)
            return HTMLResponse(probe_html(view))
        @wrapper.post("/__navigation_search_result")
        async def record(request: Request):
            data = await request.json()
            results[data["view"]] = data
            return {"recorded": True}
        wrapper.mount("/", create_app(root/"capture.sqlite3"))
        listener.bind(("127.0.0.1",0));listener.listen(128)
        origin=f"http://127.0.0.1:{listener.getsockname()[1]}"
        server=uvicorn.Server(uvicorn.Config(wrapper,log_level="warning",lifespan="off"))
        worker=Thread(target=server.run,kwargs={"sockets":[listener]},daemon=True)
        worker.start()
        try:
            deadline=monotonic()+15
            while not server.started:
                if not worker.is_alive() or monotonic()>=deadline:
                    raise RuntimeError("Local test server did not start")
                sleep(.1)
            for view in VIEWS:
                image=(output/f"{view}.png").resolve()
                cmd=[str(browser),"--headless=new","--disable-gpu","--disable-extensions",
                     "--disable-background-networking","--no-first-run","--no-default-browser-check",
                     f"--window-size={OUTER[0]},{OUTER[1]}","--force-device-scale-factor=1",
                     "--virtual-time-budget=25000","--user-data-dir="+str(root/view),
                     "--screenshot="+str(image),f"{origin}/__navigation_search/{view}"]
                process=subprocess.run(cmd,capture_output=True,timeout=90,check=False)
                result=results.get(view)
                if process.returncode!=0 or not image.is_file() or result is None:
                    result={"view":view,"passed":False,"checks":{},"details":{"error":"Missing browser result or screenshot"}}
                    results[view]=result
                else:
                    result["screenshot"]=image.name
                    result["png_dimensions"]=png_dimensions(image)
                    result["passed"]=result["passed"] and result["png_dimensions"]==list(OUTER)
                print(json.dumps(result),flush=True)
        finally:
            server.should_exit=True
            worker.join(timeout=10)
    report={"classification":"synthetic","method":"Installed Chromium, disposable same-origin CSS frames, programmatic DOM events",
            "scope":"Sampled module filtering, programmatic key events, navigation focus and geometry; not physical-device, manual keyboard, full accessibility or production acceptance.",
            "results":list(results.values()),"passed":sum(bool(r["passed"]) for r in results.values()),"total":len(VIEWS)}
    (output/"browser-results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Capture directory:",output.resolve(),flush=True)
    print(f"{report['passed']}/{report['total']} navigation-search views passed",flush=True)
    return report

if __name__=="__main__":
    report=run()
    raise SystemExit(0 if report["passed"]==report["total"] else 1)

