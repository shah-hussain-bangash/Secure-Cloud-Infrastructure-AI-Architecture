/* R01-R10 workbench. Recorded local gates never authorize enterprise release. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text,cls)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;};
 const evidenceBase="https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/blob/dashboard-development-roadmap-20261219/";
 let report=null,selected="R01",generation=0,running=false;
 function showPilot(value){
  el("delivery-pilot-checks").replaceChildren();
  if(!value){el("delivery-pilot-checks").append(make("p","No completed local pilot in this server session."));return;}
  const summary=make("p",Object.values(value.checks).filter(Boolean).length+" / "+Object.keys(value.checks).length+" bounded checks passed. Generated records only; enterprise release remains unapproved.","delivery-note");
  el("delivery-pilot-checks").append(summary);
  const list=make("ul","","delivery-check-list");
  Object.entries(value.checks).forEach(([name,passed])=>list.append(make("li",(passed?"Passed: ":"Failed: ")+name.replaceAll("_"," "))));
  el("delivery-pilot-checks").append(list);
 }
 function showPhase(){
  if(!report)return;
  const index=report.phases.findIndex(phase=>phase.id===selected),phase=report.phases[index];
  el("delivery-phase").value=selected;
  el("delivery-previous").disabled=index===0;el("delivery-next").disabled=index===report.phases.length-1;
  el("delivery-detail").replaceChildren();
  const header=make("div","","panel-head"),title=make("div");
  title.append(make("span",phase.id,"roadmap-eyebrow"),make("h3",phase.title));
  header.append(title,make("span",phase.status,phase.local_gate_verified?"delivery-badge delivery-verified":"delivery-badge"));
  el("delivery-detail").append(header);
  const grid=make("div","","delivery-detail-grid");
  [["Local implementation",phase.local_capability],["Acceptance still needed",phase.acceptance_needed],["Accountable owner",phase.owner],["Next action",phase.next_action]].forEach(([label,value])=>{
   const block=make("div");block.append(make("h4",label),make("p",value));grid.append(block);
  });
  el("delivery-detail").append(grid);
  const links=make("div","","delivery-evidence");links.append(make("h4","Review source evidence"));
  phase.evidence.forEach(path=>{const anchor=make("a",path.split("/").at(-1));anchor.href=evidenceBase+path.split("/").map(encodeURIComponent).join("/");anchor.target="_blank";anchor.rel="noopener noreferrer";links.append(anchor);});
  el("delivery-detail").append(links);
  el("delivery-detail").append(make("p",phase.local_gate_verified?"This local evidence gate is verified for the selected source. It does not supply independent approval or production release authority.":"This phase remains open. Running a local rehearsal does not replace the acceptance requirement above.","delivery-note"));
 }
 async function load(){
  const current=++generation;report=null;
  ["delivery-handoff-export","delivery-run-pilot","delivery-phase","delivery-previous","delivery-next"].forEach(id=>el(id).disabled=true);
  el("delivery-status").textContent="Loading R01-R10 evidence and remaining acceptance.";
  try{
   const response=await window.securecloudRequest("/api/development-status");
   if(!response.ok)throw Error(response.status===401?"Verify a local access session to inspect development acceptance.":"Development acceptance is unavailable. Refresh to retry.");
   const value=await response.json();if(current!==generation)return;report=value;
   el("delivery-phase").replaceChildren();
   value.phases.forEach(phase=>{const option=make("option",phase.id+" - "+phase.title);option.value=phase.id;el("delivery-phase").append(option);});
   if(!value.phases.some(phase=>phase.id===selected))selected="R01";
   el("delivery-metrics").replaceChildren();
   [["10","Work packages","R01 through R10"],[String(value.summary.local_gates_verified),"Local gates verified","Source-bound evidence only"],[String(value.summary.other_gates_pending),"Other gates pending","Provider, runtime or human evidence"],[value.pilot.last_rehearsal?.passed_local_rehearsal?"Passed locally":"Not run","Isolated pilot","No enterprise release approval"]].forEach(([count,label,note])=>{
    const card=make("article");card.append(make("strong",count),make("span",label),make("small",note));el("delivery-metrics").append(card);
   });
   el("delivery-status").textContent="Current server: "+value.runtime.database+" / "+value.runtime.access_mode+" / Python "+(value.environment.python?.actual||"unavailable")+". Provider integrations remain disconnected.";
   el("delivery-source").textContent=value.source_id||"Selected source unavailable";
   el("delivery-phase").disabled=false;el("delivery-handoff-export").disabled=false;
   el("delivery-run-pilot").disabled=running||!value.pilot.can_rehearse||value.pilot.running;
   el("delivery-pilot-role").textContent=!value.pilot.can_rehearse?"An admin role is required to run the isolated pilot in bearer mode.":value.pilot.running?"An isolated pilot is running. Refresh after it completes.":"Creates and deletes a generated test workspace. The active workspace is not modified.";
   showPhase();showPilot(value.pilot.last_rehearsal);
  }catch(error){
   if(current!==generation)return;
   el("delivery-status").textContent=error.message;el("delivery-detail").replaceChildren(make("p","Acceptance data unavailable. Existing local capabilities remain governed by server-side access checks."));
   el("delivery-metrics").replaceChildren();el("delivery-source").textContent="Unavailable";showPilot(null);
  }
 }
 el("delivery-phase").addEventListener("change",()=>{selected=el("delivery-phase").value;showPhase();});
 el("delivery-previous").addEventListener("click",()=>{if(!report)return;const index=report.phases.findIndex(phase=>phase.id===selected);if(index>0){selected=report.phases[index-1].id;showPhase();}});
 el("delivery-next").addEventListener("click",()=>{if(!report)return;const index=report.phases.findIndex(phase=>phase.id===selected);if(index<report.phases.length-1){selected=report.phases[index+1].id;showPhase();}});
 el("delivery-handoff-export").addEventListener("click",()=>{
  if(!report)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"})),anchor=make("a");
  anchor.href=url;anchor.download="securecloud-local-delivery-handoff.json";document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  el("delivery-feedback").textContent="All-phase local handoff exported. Human/provider acceptance and enterprise release remain unapproved.";
 });
 el("delivery-run-pilot").addEventListener("click",async()=>{
  if(!report?.pilot.can_rehearse||running)return;running=true;report=null;showPilot(null);
  el("delivery-handoff-export").disabled=true;el("delivery-run-pilot").disabled=true;
  el("delivery-feedback").textContent="Running an isolated generated workflow. No active-workspace restore or external connection is performed.";
  try{
   const response=await window.securecloudRequest("/api/pilot/rehearse",{method:"POST"});
   const value=await response.json();
   if(!response.ok)throw Error(typeof value.detail==="string"?value.detail:"The isolated pilot did not complete.");
   selected="R10";el("delivery-pilot-details").open=true;
   el("delivery-feedback").textContent="Isolated local pilot passed. Generated identities and records do not establish an enterprise pilot or independent approval.";
  }catch(error){el("delivery-feedback").textContent=error.message;}
  finally{running=false;await load();}
 });
 el("delivery-refresh").addEventListener("click",load);el("refresh").addEventListener("click",load);load();
})();
