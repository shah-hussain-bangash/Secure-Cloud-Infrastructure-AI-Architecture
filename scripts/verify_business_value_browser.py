"""Sampled business-value browser acceptance on isolated local fictional data.

Uses installed Edge/Chrome and measured same-origin CSS frames. This runner
dispatches DOM events, inspects the generated export Blob (not an OS download),
and simulates one local report failure. It never uses a normal browser profile.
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

VIEWS = {"desktop": 1440, "tablet": 768, "narrow": 390, "filtered-objective": 1440}
HEIGHT = 844
OUTER = (1600, 950)

PROBE = r"""
const config=__CONFIG__, frame=document.getElementById("probe");
let started=false;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(fn){
  for(let i=0;i<100;i++){if(fn())return;await pause(100);}
  throw Error("Timed out waiting for local page state");
}
async function run(){
  if(started)return;
  const w=frame.contentWindow,d=frame.contentDocument;
  if(!d||d.readyState!=="complete"||!d.querySelector("#value-objectives"))return;
  started=true;
  const checks={},details={};
  const check=(name,value)=>{checks[name]=Boolean(value);};
  const el=id=>d.getElementById(id);
  const rows=()=>Array.from(d.querySelectorAll("#value-objectives article"));
  const status=()=>el("health").dataset.state;
  const search=value=>{el("value-search").value=value;el("value-search").dispatchEvent(new w.Event("input",{bubbles:true}));};
  try{
    await until(()=>status()==="available"&&rows().length===5&&!el("refresh").disabled);
    const expected=await (await fetch("/api/business-value")).json();
    check("loaded_summary",Array.from(d.querySelectorAll("#value-summary strong")).map(x=>x.textContent).join("|")==="5|3|0|Not approved");
    check("unmeasured_objectives",rows().length===5&&rows().every(r=>r.textContent.includes("Not measured")));
    check("fictional_scenario_totals",Array.from(d.querySelectorAll("#value-scenarios tr")).map(r=>Array.from(r.querySelectorAll("td")).slice(4).map(x=>x.textContent).join("|")).join(";")==="53,000|-18,000|-33.96%;130,000|25,000|19.23%;165,000|-15,000|-9.09%");
    frame.focus();
    if(config.width<=850)el("navigation-toggle").click();
    const link=d.querySelector('nav a[href="#business-value"]');
    link.focus({preventScroll:true});link.click();
    await until(()=>w.location.hash==="#business-value"&&d.activeElement===el("business-value").querySelector("h2"));
    check("navigation_focus",config.width>850||el("workspace-navigation").hidden);
    search("PLAN-DEMO-03");
    check("workstream_search",rows().length===1&&rows()[0].textContent.includes("Reduce infrastructure design review cycle"));
    search("IAM-02");
    check("requirement_search",rows().length===1&&rows()[0].textContent.includes("IAM-02"));
    search("no-matching-fictional-item");
    check("empty_state",rows().length===0&&el("value-count").textContent==="0 of 5 objectives");
    search("");
    check("reset_search",rows().length===5);
    let captured=null,filename=null;
    const oldCreate=w.URL.createObjectURL,oldClick=w.HTMLAnchorElement.prototype.click;
    try{
      w.URL.createObjectURL=function(blob){captured=blob;return oldCreate.call(this,blob);};
      w.HTMLAnchorElement.prototype.click=function(){if(this.download==="securecloud-hypothetical-business-value.json"){filename=this.download;return;}return oldClick.call(this);};
      el("value-export").click();
      const exported=captured?JSON.parse(await captured.text()):null;
      check("export_blob_exact",filename==="securecloud-hypothetical-business-value.json"&&captured.type==="application/json"&&JSON.stringify(exported)===JSON.stringify(expected));
    }finally{w.URL.createObjectURL=oldCreate;w.HTMLAnchorElement.prototype.click=oldClick;}
    const oldFetch=w.fetch;
    try{
      w.fetch=function(url,...args){if(url==="/api/business-value")return Promise.resolve(new w.Response("Synthetic local test failure",{status:503}));return oldFetch.call(this,url,...args);};
      el("refresh").click();
      await until(()=>status()==="error"&&!el("refresh").disabled);
      check("failed_refresh_clears_value",rows().length===0&&el("value-summary").children.length===0&&el("value-scenarios").children.length===0&&el("value-export").disabled);
    }finally{w.fetch=oldFetch;}
    el("refresh").click();
    await until(()=>status()==="available"&&rows().length===5&&!el("refresh").disabled);
    check("refresh_recovers",!el("value-export").disabled&&el("value-summary").children.length===4);
    const nodes=Array.from(d.querySelectorAll("#business-value, #business-value .assessment-decision, #business-value .report-item, #business-value .value-objective-card, #business-value .filters, #business-value .table-wrap"));
    const client=d.documentElement.clientWidth,scroll=d.documentElement.scrollWidth;
    const outside=nodes.filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.left< -1||r.right>client+1);}).map(e=>e.id||e.className);
    details.viewport=[w.innerWidth,w.innerHeight];details.client_width=client;details.scroll_width=scroll;details.outside_elements=outside;details.checked_elements=nodes.length;
    check("measured_layout",w.innerWidth===config.width&&w.innerHeight===844&&scroll<=client+1&&outside.length===0);
    if(config.view==="filtered-objective"){
      search("PLAN-DEMO-03");el("value-search").closest(".filters").scrollIntoView({block:"start"});
    }else el("business-value").scrollIntoView({block:"start"});
    await pause(200);
    details.visible_section_top=Math.round(el("business-value").getBoundingClientRect().top);
  }catch(error){details.error=String(error);}
  const result={view:config.view,checks,details,passed:Object.keys(checks).length===12&&Object.values(checks).every(Boolean)&&!details.error};
  await fetch("/__business_value_result",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(result)});
}
frame.addEventListener("load",run);setInterval(run,100);
"""

def probe_html(view):
    width = VIEWS[view]
    config = json.dumps({"view": view, "width": width})
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Local business-value acceptance</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#dfe7ed;display:flex;justify-content:center;padding-top:24px}}iframe{{border:0;flex:none;background:white}}</style>
<iframe id="probe" title="Local synthetic workspace" width="{width}" height="{HEIGHT}" src="/"></iframe>
<script>{PROBE.replace('__CONFIG__',config)}</script></html>"""

def run():
    browser = browser_executable()
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("business-value-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    with TemporaryDirectory(prefix="securecloud-business-value-browser-") as temp, socket.socket() as listener:
        root = Path(temp)
        wrapper = FastAPI()
        @wrapper.get("/__business_value/{view}", response_class=HTMLResponse)
        def render(view: str):
            if view not in VIEWS:
                return HTMLResponse("Unknown view", status_code=404)
            return HTMLResponse(probe_html(view))
        @wrapper.post("/__business_value_result")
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
                     "--screenshot="+str(image),f"{origin}/__business_value/{view}"]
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
            "scope":"Sampled event handling, export Blob equality, injected local report failure and geometry; not real-device, download-to-disk, accessibility or production acceptance.",
            "results":list(results.values()),"passed":sum(bool(r["passed"]) for r in results.values()),"total":len(VIEWS)}
    (output/"browser-results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Capture directory:",output.resolve(),flush=True)
    print(f"{report['passed']}/{report['total']} business-value views passed",flush=True)
    return report

if __name__=="__main__":
    report=run()
    raise SystemExit(0 if report["passed"]==report["total"] else 1)
