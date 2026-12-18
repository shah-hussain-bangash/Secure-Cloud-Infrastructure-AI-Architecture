"use strict";
const el = id => document.getElementById(id);
const make = (tag, text, cls) => { const n=document.createElement(tag); n.textContent=text; if(cls)n.className=cls; return n; };
async function api(path, body) {
  const r = await fetch(path, body ? {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : {});
  if(!r.ok) throw new Error("Local request failed ("+r.status+")");
  return r.json();
}
const say = text => {el("feedback").textContent=text;};
let currentEvents = [], currentReport = null;
function fillRows(id, records, keys) {
  const tbody=el(id); tbody.replaceChildren();
  records.forEach(record=>{const tr=make("tr","");keys.forEach(k=>tr.append(make("td",record[k])));tbody.append(tr);});
}
function renderEvents(){
  const query=el("evidence-search").value.trim().toLowerCase(), category=el("category-filter").value;
  const rows=currentEvents.filter(e=>(!category||e.category===category)&&(!query||[e.event_id,e.asset_id,e.category].some(v=>v.toLowerCase().includes(query))));
  el("events").replaceChildren();
  rows.forEach(e=>{
    const tr=make("tr","");
    [e.event_id,e.asset_id,e.category,e.observed_at].forEach(v=>tr.append(make("td",v)));
    const td=make("td",""), b=make("button","Select evidence","secondary");b.type="button";
    b.addEventListener("click",()=>{el("event-select").value=e.event_id;el("note").focus();});td.append(b);tr.append(td);el("events").append(tr);
  });
  el("event-count").textContent=rows.length+" of "+currentEvents.length+" generated events";
}
function renderWorkspace(workspace, inventory, report){
  el("domain-list").replaceChildren();
  workspace.asset_profiles.forEach(profile=>{
    const asset=inventory.assets.find(a=>a.asset_id===profile.asset_id);
    const card=make("article","","domain-card");card.append(make("small",profile.domain),make("h3",profile.name),make("span",profile.status,"badge"),make("p",profile.summary),make("small","Evidence: "+profile.evidence_ref),make("small","Owner: "+(asset?.owner_group||"Unknown")),make("small","Observed: "+(asset?.observed_at||"Unknown")));el("domain-list").append(card);
  });
  fillRows("risk-rows",workspace.risks,["id","title","owner","impact","status","control"]);
  fillRows("control-rows",workspace.controls,["id","title","owner","status"]);
  el("report-summary").replaceChildren();
  [["In review",report.case_counts.IN_REVIEW],["Demo approved",report.case_counts.APPROVED_DEMO],["Demo returned",report.case_counts.RETURNED_DEMO],["Risk examples",report.illustrative_risk_count],["Control references",report.control_reference_count],["History records",report.history_count]].forEach(([label,v])=>{const box=make("div","","report-item");box.append(make("small",label),make("strong",String(v)));el("report-summary").append(box);});
  currentReport=report;el("export").disabled=false;
}
async function refresh() {
  try {
    const [h, inv, data, workspace, report]=await Promise.all([api("/api/health"),api("/api/inventory"),api("/api/cases"),api("/api/workspace"),api("/api/report")]);
    el("health").textContent=h.status==="available"?"Local API available":"Unavailable";
    el("assets-count").textContent=inv.assets.length;
    el("events-count").textContent=inv.intake_counts.accepted;
    el("duplicates-count").textContent=inv.intake_counts.duplicates;
    el("reject-count").textContent=inv.intake_counts.rejected;
    const selection=el("event-select").value;el("event-select").replaceChildren();
    inv.events.forEach(e=>{const opt=make("option",e.event_id+" · "+e.category);opt.value=e.event_id;el("event-select").append(opt);});
    if(inv.events.some(e=>e.event_id===selection))el("event-select").value=selection;
    currentEvents=inv.events;renderEvents();renderWorkspace(workspace,inv,report);
    el("case-list").replaceChildren(); el("history-list").replaceChildren();
    if(!data.cases.length)el("case-list").append(make("p","No demo cases yet."));
    data.cases.forEach(c=>{
      const card=make("article","","case"); card.append(make("strong",c.id),make("small",c.event_id),make("span",c.state,"badge"),make("p",c.note));
      if(c.state==="IN_REVIEW"){
        const form=make("form","");const label=make("label","Fictional review rationale"),inp=make("input","");
        inp.required=true; inp.maxLength=500; inp.placeholder="Local example only";label.append(inp);form.append(label);
        ["approved","returned"].forEach(decision=>{
          const btn=make("button",decision==="approved"?"Approve demo":"Return demo","secondary");btn.type="button";btn.addEventListener("click",async()=>{
            if(!inp.value.trim()){inp.reportValidity();say("Enter a fictional rationale.");return;}
            btn.disabled=true;
            try{await api("/api/cases/"+encodeURIComponent(c.id)+"/demo-review",{decision,rationale:inp.value});say("Demo decision recorded.");await refresh();}
            catch(e){say(e.message);btn.disabled=false;}
          });form.append(btn);
        });form.addEventListener("submit",e=>e.preventDefault());card.append(form);
      }el("case-list").append(card);
    });
    if(!data.history.length)el("history-list").append(make("p","No demo history yet."));
    data.history.forEach(h=>el("history-list").append(make("div",h.case_id+" · "+h.kind+" · "+h.detail+" · "+h.at,"history-item")));
  }catch(e){el("health").textContent="Local API unavailable";el("export").disabled=true;currentReport=null;say(e.message);}
}
el("case-form").addEventListener("submit",async e=>{
  e.preventDefault();const submit=e.currentTarget.querySelector("button");submit.disabled=true;
  try{await api("/api/cases",{event_id:el("event-select").value,note:el("note").value});el("note").value="";say("Synthetic case created.");await refresh();}
  catch(e){say(e.message);}finally{submit.disabled=false;}
});
el("category-filter").addEventListener("change",renderEvents);
el("evidence-search").addEventListener("input",renderEvents);
el("export").addEventListener("click",()=>{
  if(!currentReport)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(currentReport,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-synthetic-report.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);el("report-status").textContent="Synthetic aggregate report prepared.";
});
el("refresh").addEventListener("click",refresh);refresh();
