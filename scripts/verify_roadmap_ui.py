"""Standalone sampled UI checks. Serves static assets with intentionally unavailable APIs."""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
from threading import Thread
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RESULTS = {}
CLIENT = None
PROBE = r'''
const frame=document.querySelector('iframe');
frame.addEventListener('load',async()=>{
 const w=frame.contentWindow,d=frame.contentDocument,el=id=>d.getElementById(id),checks={};
 const check=(k,v)=>checks[k]=!!v;
 if(APPLICATION){
  for(let i=0;i<100&&el('health').dataset.state==='loading';i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('application_data_loaded',el('health').dataset.state==='available'&&el('assets-count').textContent!=='-');
 }
 const cards=()=>Array.from(d.querySelectorAll('.roadmap-card'));
 const search=v=>{el('roadmap-search').value=v;el('roadmap-search').dispatchEvent(new w.Event('input'));};
 const filter=v=>{el('roadmap-filter').value=v;el('roadmap-filter').dispatchEvent(new w.Event('change'));};
 check('all_phases',cards().length===30);
 check('unique_ids',new Set(Array.from(d.querySelectorAll('[id]'),n=>n.id)).size===d.querySelectorAll('[id]').length);
 check('local_links_resolve',Array.from(d.querySelectorAll('a[href^="#"]')).every(a=>d.getElementById(a.hash.slice(1))));
 filter('planned');check('planned_filter',cards().length===7&&cards().every(c=>c.dataset.status==='planned'));
 search('PostgreSQL');check('combined_search',cards().length===1&&cards()[0].textContent.includes('R04'));
 search('no-such-phase');check('empty_state',cards().length===0&&!!d.querySelector('.roadmap-empty'));
 el('roadmap-reset').click();check('reset_and_focus',cards().length===30&&d.activeElement===el('roadmap-search'));
 filter('blocked');check('blocked_filter',cards().length===1&&cards()[0].textContent.includes('R09'));
 filter('review');check('review_filter',cards().length===2);
 filter('documented');check('documented_filter',cards().length===20);
 el('roadmap-reset').click();
 let exported=null;w.URL.createObjectURL=blob=>{exported=blob;return 'blob:ui-test';};
 const originalClick=w.HTMLAnchorElement.prototype.click;
 w.HTMLAnchorElement.prototype.click=function(){};el('roadmap-export').click();
 w.HTMLAnchorElement.prototype.click=originalClick;
 const exportData=exported?JSON.parse(await exported.text()):{};
 check('full_export',exportData.phases?.length===30&&exportData.phases.filter(p=>p.status==='blocked').length===1);
 const nav=el('workspace-navigation');if(nav.hidden)el('navigation-toggle').click();
 el('navigation-search').value='development phases';el('navigation-search').dispatchEvent(new w.Event('input'));
 const shown=Array.from(nav.querySelectorAll('.nav-group a')).filter(a=>!a.hidden);
 check('module_search',shown.length===1&&shown[0].hash==='#development-roadmap');
 shown[0].click();check('navigation_destination',w.location.hash==='#development-roadmap'&&(w.innerWidth>850||nav.hidden));
 filter('review');const card=cards()[0];card.querySelector('summary').click();
 check('expand_details',card.open&&card.querySelector('dd').textContent.length>0);
 el('development-roadmap').scrollIntoView();
 const client=d.documentElement.clientWidth;
 const outside=Array.from(d.querySelectorAll('.roadmap-panel,.roadmap-metrics article,.roadmap-next,.roadmap-filters input,.roadmap-filters select,.roadmap-card')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);}).map(n=>n.id||n.className);
 check('responsive_geometry',w.innerWidth===WIDTH&&d.documentElement.scrollWidth<=client+1&&outside.length===0);
 const details={width:w.innerWidth,client,scroll:d.documentElement.scrollWidth,outside};
 await fetch('/result',{method:'POST',body:JSON.stringify({width:WIDTH,checks,details,passed:Object.values(checks).every(Boolean)})});
});
'''

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith('/probe/'):
            width=int(self.path.rsplit('/',1)[1])
            script=PROBE.replace('WIDTH',str(width)).replace('APPLICATION','true' if CLIENT else 'false')
            body=(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;display:flex;justify-content:center}}iframe{{border:0;flex:none}}</style><iframe title="Dashboard UI check" width="{width}" height="900" src="/"></iframe><script>{script}</script>').encode()
            self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body)
        elif self.path.startswith('/api/') and CLIENT:
            response=CLIENT.get(self.path)
            self.send_response(response.status_code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(response.content)
        else:
            super().do_GET()

    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        RESULTS[data['width']]=data
        self.send_response(200);self.end_headers();self.wfile.write(b'{}')

def run():
    global CLIENT
    application='--application' in sys.argv
    output=ROOT/'evidence'/('roadmap-ui-integrated' if application else 'roadmap-ui')
    output.mkdir(parents=True,exist_ok=True)
    browser=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'securecloud'/'static')))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with TemporaryDirectory(prefix='roadmap-browser-') as temp:
            if application:
                sys.path.insert(0,str(ROOT))
                from fastapi.testclient import TestClient
                from securecloud.app import create_app
                CLIENT=TestClient(create_app(Path(temp)/'probe.sqlite'))
            for width in [1440,768,390,320]:
                process=subprocess.run([str(browser),'--headless=new','--disable-gpu','--in-process-gpu','--no-sandbox','--no-first-run','--disable-background-networking',f'--user-data-dir={temp}/{width}','--window-size=1600,1000','--force-device-scale-factor=1','--virtual-time-budget=10000',f'--screenshot={output / (str(width)+".png")}',f'http://127.0.0.1:{server.server_port}/probe/{width}'],capture_output=True,timeout=45)
                if process.returncode or width not in RESULTS:
                    raise RuntimeError(f'Browser probe missing for {width}, exit {process.returncode}: {process.stderr[-1000:]}')
                print(json.dumps(RESULTS[width]),flush=True)
    finally:
        server.shutdown();server.server_close()
        if CLIENT:
            CLIENT.close()
    report={'scope':('Real local application APIs via isolated TestClient database.' if application else 'Standalone static UI; APIs intentionally unavailable.')+' Programmatic interactions in measured Chrome CSS frames; not manual accessibility or physical device acceptance.','results':list(RESULTS.values())}
    (output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return all(r['passed'] for r in RESULTS.values())

if __name__=='__main__':
    raise SystemExit(0 if run() else 1)
