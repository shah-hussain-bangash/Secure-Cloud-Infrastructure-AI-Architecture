"""Measure real CSS layout widths in isolated same-origin iframe viewports.

No external pages, browser profiles, real credentials or persistent data. The
wrapper is mounted only in this test runner, never in the application.
"""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import json
import socket
import subprocess

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import uvicorn
from scripts.capture_current_portfolio import png_dimensions
from scripts.capture_portfolio import browser_executable
from securecloud.app import create_app

WIDTHS = (320, 390, 768, 1440)
PAGES = {"signin": "/signin.html", "overview": "/"}
HEIGHT = 844
OUTER_WIDTH = 1600
OUTER_HEIGHT = 950

def probe_html(name, width):
    route = PAGES[name]
    config = json.dumps({"page": name, "width": width})
    return """<!doctype html><html lang="en"><meta charset="utf-8">
    <title>Local responsive layout probe</title><style>
    *{box-sizing:border-box}body{margin:0;background:#dfe7ed;display:flex;justify-content:center;padding-top:24px}
    iframe{border:0;flex:none;background:white}</style>
    <iframe id="probe" title="Local synthetic workspace" width="%d" height="%d" src="%s"></iframe>
    <script>
    const cfg=%s;const frame=document.getElementById('probe');
    let completed=false;
    function measure(){
      if(completed)return;
      const w=frame.contentWindow,d=frame.contentDocument;
      if(!d||d.readyState!=='complete')return;
      const overview=cfg.page==='overview';
      if(overview&&(!d.querySelector('#health[data-state="available"]')||
                   d.querySelectorAll('.portfolio-metric').length!==8))return;
      if(!overview&&!d.querySelector('#demo-signin'))return;
      const vw=w.innerWidth, root=d.documentElement, client=root.clientWidth;
      const selectors=overview?['.sidebar','.topbar','.page-lead','.banner',
        '.portfolio-overview','.portfolio-metric','.portfolio-capabilities article',
        '.portfolio-tour li','.table-wrap']:['.signin-visual','.signin-brand',
        '.signin-hero-copy','.signin-form-column','.signin-form-card','#demo-user',
        '#demo-password','#toggle-password','.signin-submit','.demo-credentials'];
      const nodes=selectors.flatMap(s=>Array.from(d.querySelectorAll(s)));
      const outside=nodes.filter(e=>{let r=e.getBoundingClientRect();
        return r.width>0&&(r.left < -1 || r.right > client+1);})
        .map(e=>e.id||e.className);
      const n=d.querySelector('#navigation-toggle');
      const nav=d.querySelector('#workspace-navigation');
      const navigation=overview?(vw<=850?(!n.hidden&&nav.hidden):(n.hidden&&!nav.hidden)):null;
      const result={page:cfg.page,requested_width:cfg.width,inner_width:vw,
        inner_height:w.innerHeight,client_width:client,scroll_width:root.scrollWidth,
        outside_elements:outside,checked_elements:nodes.length,
        metrics:overview?d.querySelectorAll('.portfolio-metric').length:null,
        nav_state_ok:navigation,
        passed:vw===cfg.width&&w.innerHeight===%d&&root.scrollWidth<=client+1&&
          outside.length===0&&nodes.length>0&&(!overview||navigation)};
      completed=true;
      fetch('/__frame_result',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(result)}).then(()=>document.title='Measured '+cfg.page+' '+vw);
    }
    frame.addEventListener('load',measure);setInterval(measure,100);
    </script></html>""" % (width, HEIGHT, route, config, HEIGHT)

def run():
    browser = browser_executable()
    output = Path("portfolio-captures") / datetime.now(timezone.utc).strftime("responsive-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    with TemporaryDirectory(prefix="securecloud-frame-") as tmp, socket.socket() as listener:
        root = Path(tmp)
        wrapper = FastAPI()
        @wrapper.get("/__frame/{name}/{width}", response_class=HTMLResponse)
        def render(name: str, width: int):
            if name not in PAGES or width not in WIDTHS:
                return HTMLResponse("Unknown test view", status_code=404)
            return HTMLResponse(probe_html(name, width))
        @wrapper.post("/__frame_result")
        async def record(request: Request):
            data = await request.json()
            results[(data["page"], data["requested_width"])] = data
            return {"recorded": True}
        wrapper.mount("/", create_app(root / "demo.sqlite3"))
        listener.bind(("127.0.0.1",0))
        listener.listen(128)
        origin = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(wrapper, log_level="warning", lifespan="off"))
        worker = Thread(target=server.run, kwargs={"sockets":[listener]}, daemon=True)
        worker.start()
        try:
            deadline=monotonic()+15
            while not server.started:
                if not worker.is_alive() or monotonic()>=deadline:
                    raise RuntimeError("Local frame server did not start")
                sleep(.1)
            for name in PAGES:
                for width in WIDTHS:
                    image=(output/f"{name}-{width}.png").resolve()
                    command=[str(browser),"--headless=new","--disable-gpu","--disable-extensions",
                        "--disable-background-networking","--no-first-run","--no-default-browser-check",
                        f"--window-size={OUTER_WIDTH},{OUTER_HEIGHT}","--force-device-scale-factor=1",
                        "--virtual-time-budget=9000","--user-data-dir="+str(root/f"{name}-{width}"),
                        "--screenshot="+str(image),f"{origin}/__frame/{name}/{width}"]
                    process=subprocess.run(command,capture_output=True,timeout=60,check=False)
                    key=(name,width)
                    result=results.get(key)
                    if process.returncode!=0 or not image.is_file() or result is None:
                        result={"page":name,"requested_width":width,"passed":False,"failure":"Missing frame measurement or screenshot"}
                        results[key]=result
                    else:
                        result["screenshot"]=image.name
                        result["png_dimensions"]=png_dimensions(image)
                        result["passed"]=bool(result["passed"] and result["png_dimensions"]==[OUTER_WIDTH,OUTER_HEIGHT])
                    print(json.dumps(result),flush=True)
        finally:
            server.should_exit=True
            worker.join(timeout=10)
    report={"classification":"synthetic","method":"Measured same-origin iframe CSS viewports in installed desktop Chromium",
            "scope":"Layout geometry and loaded state only; no mobile device emulation, interaction or accessibility audit.",
            "results":list(results.values()),"passed":sum(bool(x["passed"]) for x in results.values()),"total":len(PAGES)*len(WIDTHS)}
    (output/"frame-results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Capture directory:",output.resolve(),flush=True)
    print(f"{report['passed']}/{report['total']} frame geometry checks passed",flush=True)
    return report

if __name__=="__main__":
    report=run()
    raise SystemExit(0 if report["passed"]==report["total"] else 1)
