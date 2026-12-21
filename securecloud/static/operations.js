/* Local readiness and content-free telemetry. No automatic polling or persistence. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 let snapshot=null,generation=0;
 const value=n=>n===null?"No samples":String(n);
 function clear(){
  snapshot=null;el("operations-export").disabled=true;
  ["operations-checks","operations-summary","operations-rows","operations-buckets"].forEach(id=>el(id).replaceChildren());
  el("operations-metrics-status").textContent="Waiting for access and local observations.";
 }
 function renderMetrics(report){
  el("operations-summary").replaceChildren();el("operations-rows").replaceChildren();el("operations-buckets").replaceChildren();
  if(!report)return;
  const s=report.summary;
  [["Observed API requests",String(s.requests)],["4xx / 5xx responses",s.status_classes["4xx"]+" / "+s.status_classes["5xx"]],["Mean time to headers",value(s.mean_header_ms)+(s.mean_header_ms===null?"":" ms")],["Header p95 bucket",s.p95_header_bucket]].forEach(([label,text])=>{
   const card=make("article");card.append(make("small",label),make("strong",text));el("operations-summary").append(card);
  });
  report.series.forEach(series=>{
   const row=make("tr");
   [series.method,series.route_template,String(series.requests),String(series.status_classes["4xx"]),String(series.status_classes["5xx"]),value(series.mean_header_ms),series.p95_header_bucket].forEach(text=>row.append(make("td",text)));
   el("operations-rows").append(row);
  });
  if(!report.series.length){const row=make("tr"),cell=make("td","No API observations in this app instance yet.");cell.colSpan=7;row.append(cell);el("operations-rows").append(row);}
  s.duration_histogram.forEach(bucket=>{const row=make("tr");row.append(make("td",bucket.upper_ms===null?"> 5000":String(bucket.upper_ms)),make("td",String(bucket.count)));el("operations-buckets").append(row);});
  el("operations-metrics-status").textContent=report.series.length+" bounded route/method series · app uptime "+report.uptime_seconds+" seconds. Counters reset for a new app instance. Metrics requests are excluded.";
 }
 async function load(){
  const current=++generation;clear();el("operations-feedback").textContent="";el("operations").setAttribute("aria-busy","true");el("operations-status").textContent="Checking local prerequisites.";
  try{
   const response=await window.securecloudRequest("/api/operations/readiness");
   if(!response.ok&&response.status!==503)throw Error("Verify a local session, then refresh operations.");
   const readiness=await response.json();if(current!==generation)return;
   if(readiness.classification!=="local_reference_readiness")throw Error("Local readiness is unavailable.");
   Object.entries(readiness.checks).forEach(([name,passed])=>{
    const item=make("p",(passed?"Passed: ":"Needs attention: ")+name.replaceAll("_"," "));item.dataset.passed=String(passed);el("operations-checks").append(item);
   });
   el("operations-status").textContent=(readiness.ready_for_local_reference?"Local reference prerequisites passed.":"Local prerequisites need attention.")+" Database: "+readiness.database.kind+". Liveness and release approval are separate.";
   let metrics=null,note="Admin access is required to inspect request metrics in bearer mode.";
   if(readiness.can_read_metrics){
    try{
     const result=await window.securecloudRequest("/api/operations/metrics");if(current!==generation)return;
     if(!result.ok)throw Error();
     metrics=await result.json();if(current!==generation)return;renderMetrics(metrics);note="App-instance API observations only.";
    }catch{
     if(current!==generation)return;
     note="Request metrics are unavailable. Readiness details can still be exported.";el("operations-metrics-status").textContent=note;
    }
   }else{el("operations-metrics-status").textContent=note;}
   snapshot={classification:"private_local_operations_snapshot",readiness,metrics,metrics_scope:note,
             production_ready:false,enterprise_release_approved:false,
             scope:"Local prerequisite checks and optional admin-only, in-memory API aggregates. No hosted monitoring, provider health, audit completeness, SLA or release approval is established."};
   el("operations-export").disabled=false;
  }catch(error){if(current===generation){clear();el("operations-status").textContent=error.message;}}
  finally{if(current===generation)el("operations").setAttribute("aria-busy","false");}
 }
 el("operations-export").addEventListener("click",()=>{
  if(!snapshot)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)],{type:"application/json"})),anchor=make("a");
  anchor.href=url;anchor.download="securecloud-private-local-operations.json";document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  el("operations-feedback").textContent=snapshot.metrics?"Local readiness and admin API aggregates exported.":"Local readiness exported; no request metrics included.";
 });
 el("operations-refresh").addEventListener("click",load);el("refresh").addEventListener("click",load);load();
})();
