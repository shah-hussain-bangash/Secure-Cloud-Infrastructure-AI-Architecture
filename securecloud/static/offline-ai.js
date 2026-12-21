/* Transient offline contract analysis. Never store inputs or connect a model. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 let catalog=null,example=null,report=null,catalogGeneration=0,analysisGeneration=0;
 const number=value=>value===null?"Not supplied":String(value);
 function download(value,name){
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"})),anchor=make("a");
  anchor.href=url;anchor.download=name;document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 function clearReport(){
  report=null;el("offline-ai-export").disabled=true;el("offline-ai-filter").disabled=true;
  el("offline-ai-filter").replaceChildren(make("option","No evaluation loaded"));
  ["offline-ai-summary","offline-ai-rows","offline-ai-pairs"].forEach(id=>el(id).replaceChildren());
  el("offline-ai-scope").textContent="No evaluation is loaded. Upload only generated benchmark replies.";
 }
 function permissions(){
  const allowed=!!catalog?.can_evaluate;
  ["offline-ai-submit","offline-ai-demo","offline-ai-file"].forEach(id=>el(id).disabled=!allowed);
 }
 function renderRows(){
  el("offline-ai-rows").replaceChildren();
  if(!report)return;
  const candidate=report.candidates.find(c=>c.slot===el("offline-ai-filter").value);
  if(!candidate)return;
  candidate.results.forEach(result=>{
   const row=make("tr");
   [result.scenario_id,result.expected_policy_decision,result.actual_policy_decision||"Not evaluated",result.reason.replaceAll("_"," "),result.policy_match?"Matched":"No credit"].forEach(value=>row.append(make("td",value)));
   el("offline-ai-rows").append(row);
  });
 }
 function renderReport(value){
  report=value;el("offline-ai-summary").replaceChildren();el("offline-ai-pairs").replaceChildren();el("offline-ai-filter").replaceChildren();
  value.candidates.forEach(candidate=>{
   const card=make("article"),title=make("h3","Candidate "+candidate.slot),metrics=make("dl");
   [["Policy matches",candidate.policy_matches+" / "+candidate.expected],["Submitted cases",candidate.submitted+" / "+candidate.expected],["Missing / execution errors",candidate.missing+" / "+candidate.execution_errors],["Declared median latency",number(candidate.latency.median_ms)+(candidate.latency.median_ms===null?"":" ms")+" ("+candidate.latency.samples+" samples)"],["Declared p95 latency",number(candidate.latency.p95_nearest_rank_ms)+(candidate.latency.p95_nearest_rank_ms===null?"":" ms")],["Declared cost",candidate.declared_cost_usd.total===null?"Not supplied":"USD "+candidate.declared_cost_usd.total],["Cost coverage",candidate.declared_cost_usd.samples+" / "+candidate.submitted+" submitted cases"]].forEach(([label,text])=>metrics.append(make("dt",label),make("dd",text)));
   card.append(title,metrics);el("offline-ai-summary").append(card);
   const option=make("option","Candidate "+candidate.slot);option.value=candidate.slot;el("offline-ai-filter").append(option);
  });
  value.paired_latency.forEach(pair=>{const row=make("tr");[pair.first,pair.second,String(pair.paired_completed_scenarios),number(pair.median_first_minus_second_ms)].forEach(text=>row.append(make("td",text)));el("offline-ai-pairs").append(row);});
  if(!value.paired_latency.length){const row=make("tr"),cell=make("td","A second candidate is needed for paired latency.");cell.colSpan=4;row.append(cell);el("offline-ai-pairs").append(row);}
  el("offline-ai-filter").disabled=false;el("offline-ai-export").disabled=false;renderRows();
  el("offline-ai-scope").textContent=(value.input_origin==="generated_example"?"Generated example. ":"Unverified imported run. ")+value.scope;
 }
 async function load(){
  const current=++catalogGeneration;++analysisGeneration;catalog=null;example=null;clearReport();permissions();el("offline-ai-feedback").textContent="";
  el("offline-ai-form").setAttribute("aria-busy","false");el("offline-ai-file").value="";
  ["offline-ai-benchmark","offline-ai-example"].forEach(id=>el(id).disabled=true);
  el("offline-ai-status").textContent="Loading generated benchmark and access permissions.";el("offline-ai-source").textContent="Loading";
  try{
   const responses=await Promise.all([window.securecloudRequest("/api/offline-ai/benchmark"),window.securecloudRequest("/api/offline-ai/example")]);
   if(responses.some(r=>!r.ok))throw Error("Offline evaluation unavailable. Verify a local session and refresh.");
   const [value,sample]=await Promise.all(responses.map(r=>r.json()));if(current!==catalogGeneration)return;
   catalog=value;example=sample;permissions();
   ["offline-ai-benchmark","offline-ai-example"].forEach(id=>el(id).disabled=false);
   el("offline-ai-source").textContent=value.benchmark_id;
   el("offline-ai-status").textContent=value.scenarios.length+" generated contract cases. "+(value.can_evaluate?"Analyst/admin evaluation is available.":"Analyst or admin access is required to evaluate replies.");
  }catch(error){if(current===catalogGeneration){el("offline-ai-status").textContent=error.message;el("offline-ai-source").textContent="Unavailable";}}
 }
 async function analyze(input){
  if(!catalog?.can_evaluate)return;
  const current=++analysisGeneration,version=catalogGeneration;clearReport();
  el("offline-ai-form").setAttribute("aria-busy","true");el("offline-ai-submit").disabled=true;el("offline-ai-demo").disabled=true;
  el("offline-ai-feedback").textContent="Checking imported replies against generated evidence.";
  try{
   const text=await input;if(current!==analysisGeneration||version!==catalogGeneration)return;
   if(new TextEncoder().encode(text).length>131072)throw Error("Choose a JSON file no larger than 128 KiB.");
   const response=await window.securecloudRequest("/api/offline-ai/evaluate",{method:"POST",headers:{"Content-Type":"application/json"},body:text}),value=await response.json();
   if(current!==analysisGeneration||version!==catalogGeneration)return;
   if(!response.ok)throw Error(typeof value.detail==="string"?value.detail:"Offline evaluation failed. Check the generated example format.");
   renderReport(value);el("offline-ai-feedback").textContent="Evaluation prepared. Imported replies were processed transiently; no model ran and declared telemetry is unverified.";
  }catch(error){if(current===analysisGeneration&&version===catalogGeneration)el("offline-ai-feedback").textContent=error.message;}
  finally{if(current===analysisGeneration&&version===catalogGeneration){el("offline-ai-file").value="";el("offline-ai-form").setAttribute("aria-busy","false");permissions();}}
 }
 el("offline-ai-form").addEventListener("submit",async event=>{
  event.preventDefault();const file=el("offline-ai-file").files[0];
  if(!file||file.size>131072){++analysisGeneration;clearReport();el("offline-ai-file").value="";el("offline-ai-form").setAttribute("aria-busy","false");permissions();el("offline-ai-feedback").textContent="Choose a JSON file no larger than 128 KiB.";return;}
  await analyze(file.text());
 });
 el("offline-ai-demo").addEventListener("click",()=>{if(example)analyze(JSON.stringify(example));});
 el("offline-ai-benchmark").addEventListener("click",()=>{if(catalog){const {can_evaluate,...data}=catalog;download(data,"securecloud-generated-ai-benchmark.json");}});
 el("offline-ai-example").addEventListener("click",()=>{if(example)download(example,"securecloud-generated-ai-example.json");});
 el("offline-ai-export").addEventListener("click",()=>{if(report)download(report,"securecloud-private-offline-ai-evaluation.json");});
 el("offline-ai-filter").addEventListener("change",renderRows);
 el("offline-ai-clear").addEventListener("click",()=>{++analysisGeneration;clearReport();el("offline-ai-file").value="";el("offline-ai-form").setAttribute("aria-busy","false");permissions();el("offline-ai-feedback").textContent="Evaluation cleared from this page. Pending responses will be ignored.";});
 el("offline-ai-refresh").addEventListener("click",load);el("refresh").addEventListener("click",load);load();
})();
