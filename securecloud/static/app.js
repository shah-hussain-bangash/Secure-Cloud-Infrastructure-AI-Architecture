"use strict";
const el = id => document.getElementById(id);
const make = (tag, text, cls) => { const n=document.createElement(tag); n.textContent=text; if(cls)n.className=cls; return n; };
async function api(path, body) {
  const r = await fetch(path, body ? {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : {});
  if(!r.ok) throw new Error("Local request failed ("+r.status+")");
  return r.json();
}
const say = text => {el("feedback").textContent=text;};
async function refresh() {
  try {
    const [h, inv, data]=await Promise.all([api("/api/health"),api("/api/inventory"),api("/api/cases")]);
    el("health").textContent=h.status==="available"?"Local API available":"Unavailable";
    el("assets-count").textContent=inv.assets.length;
    el("events-count").textContent=inv.intake_counts.accepted;
    el("duplicates-count").textContent=inv.intake_counts.duplicates;
    el("reject-count").textContent=inv.intake_counts.rejected;
    const selection=el("event-select").value; el("events").replaceChildren(); el("event-select").replaceChildren();
    inv.events.forEach(e=>{
      const opt=make("option",e.event_id+" · "+e.category); opt.value=e.event_id; el("event-select").append(opt);
      const tr=make("tr","");
      [e.event_id,e.asset_id,e.category,e.observed_at].forEach(v=>tr.append(make("td",v)));
      const td=make("td",""), b=make("button","Select evidence","secondary"); b.type="button";
      b.addEventListener("click",()=>{el("event-select").value=e.event_id;el("note").focus();});td.append(b);tr.append(td);el("events").append(tr);
    });
    if(inv.events.some(e=>e.event_id===selection))el("event-select").value=selection;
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
  }catch(e){el("health").textContent="Local API unavailable";say(e.message);}
}
el("case-form").addEventListener("submit",async e=>{
  e.preventDefault();const submit=e.currentTarget.querySelector("button");submit.disabled=true;
  try{await api("/api/cases",{event_id:el("event-select").value,note:el("note").value});el("note").value="";say("Synthetic case created.");await refresh();}
  catch(e){say(e.message);}finally{submit.disabled=false;}
});
el("refresh").addEventListener("click",refresh);refresh();
