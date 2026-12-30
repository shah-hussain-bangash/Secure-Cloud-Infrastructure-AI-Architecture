"use strict";
const el = id => document.getElementById(id);
const make = (tag, text, cls) => { const n=document.createElement(tag); n.textContent=text; if(cls)n.className=cls; if(cls==="badge"){const tones={"Review due":"review","Stale example":"review","IN_REVIEW":"review","PENDING_DEMO":"review","APPROVED_DEMO":"complete","ACCEPTED_DEMO":"complete","RETURNED_DEMO":"returned"};n.dataset.tone=tones[text]||"neutral";} return n; };
async function api(path, body, headers={}) {
  const request=(typeof window!=="undefined"&&window.securecloudRequest)||fetch;
  const r = await request(path, body ? {method:"POST",headers:{"Content-Type":"application/json",...headers},body:JSON.stringify(body)} : {});
  if(!r.ok) throw new Error("Local request failed ("+r.status+")");
  return r.json();
}
const say = text => {el("feedback").textContent=text;};
let currentEvents = [], currentReport = null;
let evidenceState="loading",caseSubmitting=false;
const eventCategories={"posture-review":"Posture review","compliance-review":"Compliance review","source-freshness":"Source freshness"};
function showEmpty(tbody, count, message){
  const tr=make("tr",""), td=make("td",message,"empty-cell");td.colSpan=count;tr.append(td);tbody.append(tr);
}
function fillRows(id, records, keys) {
  const tbody=el(id); tbody.replaceChildren();
  if(!records.length)showEmpty(tbody,keys.length,"No matching records.");
  records.forEach(record=>{const tr=make("tr","");keys.forEach(k=>tr.append(make("td",record[k])));tbody.append(tr);});
}
function selectedEvidence(){return currentEvents.find(event=>event.event_id===el("event-select").value);}
function syncCaseAction(){
  el("case-create").disabled=caseSubmitting||evidenceState!=="ready"||!selectedEvidence();
  el("case-create").setAttribute("aria-busy",String(caseSubmitting));
}
function caseDraftMatches(snapshot){
  return el("event-select").value===snapshot.event_id&&el("note").value===snapshot.raw_note;
}
function showSubmittedCase(payload,state){
  el("case-submitted").hidden=false;
  el("case-submitted").dataset.state=state;
  el("case-submitted-event").textContent=payload.event_id;
  el("case-submitted-note").textContent=payload.note;
  el("case-submitted-state").textContent={pending:"Submitting the captured draft. You can continue editing the form.",recorded:"Recorded by the local API. This is not an approval.",unconfirmed:"Result unconfirmed. Restore the event and note below before retrying this same request."}[state];
}
function renderEvidenceContext(){
  const event=selectedEvidence(),root=el("evidence-context");root.replaceChildren();
  root.dataset.state=evidenceState;
  if(!event){root.append(make("p",evidenceState==="loading"?"Loading evidence context…":"No event is available. Refresh data to retry."));syncCaseAction();return;}
  root.append(make("strong",event.event_id));
  const details=make("dl","");
  [["Asset",event.asset_id],["Category",eventCategories[event.category]||event.category],["Source",event.source_ref],["Observed (UTC)",event.observed_at]].forEach(([label,value])=>details.append(make("dt",label),make("dd",value)));
  root.append(details);
  if(evidenceState!=="ready")root.append(make("p",evidenceState==="refreshing"?"Refreshing evidence. Your note is preserved.":"Last loaded evidence. Refresh successfully before creating a case.","evidence-warning"));
  syncCaseAction();
}
function renderNoteCount(){el("note-count").textContent=el("note").value.length+" / 500";}
function renderEvents(){
  const query=el("evidence-search").value.trim().toLowerCase(), category=el("category-filter").value,order=el("evidence-sort").value;
  const rows=currentEvents.filter(e=>(!category||e.category===category)&&(!query||[e.event_id,e.asset_id,e.category,eventCategories[e.category]||"",e.source_ref].some(v=>String(v||"").toLowerCase().includes(query))));
  rows.sort((a,b)=>{
    const byId=a.event_id<b.event_id?-1:a.event_id>b.event_id?1:0;
    return order==="event"?byId:((Date.parse(a.observed_at)-Date.parse(b.observed_at))*(order==="newest"?-1:1)||byId);
  });
  el("inventory").setAttribute("aria-busy",String(evidenceState==="loading"||evidenceState==="refreshing"));
  el("inventory").dataset.state=evidenceState;
  el("evidence-reset").disabled=!query&&!category;
  el("evidence-state").textContent={loading:"Loading generated observations.",refreshing:"Refreshing observations. Previously loaded rows remain visible; case creation is paused.",ready:"Generated observations loaded. Select an event to inspect its source before review.",stale:"Refresh failed. These are last loaded rows; refresh successfully before creating a case.",unavailable:"Evidence is unavailable. Use Refresh data to retry. Your note has been preserved."}[evidenceState];
  el("events").replaceChildren();
  if(!rows.length){
    const message=evidenceState==="loading"?"Loading evidence…":evidenceState==="unavailable"?"Evidence unavailable. Refresh data to retry.":currentEvents.length?"No matching evidence. Clear filters or change your search.":"No generated evidence is available in this dataset.";
    showEmpty(el("events"),5,message);
  }
  rows.forEach(e=>{
    const tr=make("tr","");tr.dataset.selected=String(e.event_id===el("event-select").value);
    const eventCell=make("td","");eventCell.append(make("strong",e.event_id),make("small",e.source_ref));tr.append(eventCell,make("td",e.asset_id));
    const categoryCell=make("td","");categoryCell.append(make("span",eventCategories[e.category]||e.category,"evidence-category"));tr.append(categoryCell);
    const observed=make("td","");const time=make("time",e.observed_at);time.dateTime=e.observed_at;observed.append(time);tr.append(observed);
    const td=make("td",""), b=make("button","Select evidence","secondary");b.type="button";b.setAttribute("aria-label","Select evidence "+e.event_id);b.disabled=evidenceState!=="ready";
    b.addEventListener("click",()=>{el("event-select").value=e.event_id;renderEvidenceContext();renderEvents();location.hash="cases";el("note").focus();});td.append(b);tr.append(td);el("events").append(tr);
  });
  el("event-count").textContent=evidenceState==="loading"||evidenceState==="unavailable"?"No current evidence result.":rows.length+" of "+currentEvents.length+" generated events"+(evidenceState==="stale"?" · last loaded":"");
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
// Unsent review text is scoped to a stable record/revision in this page only.
const reviewEditors=new Map();
let reviewReadId=0,reviewRenderId=0,reviewDataReady=false,activeReviewKeys=new Set();
function syncReviewEditors(){
  document.querySelectorAll(".review-editor").forEach(form=>{
    const state=reviewEditors.get(form.dataset.reviewKey);if(!state)return;
    form.setAttribute("aria-busy",String(state.pending));
    form.querySelector("input").readOnly=state.pending||state.recorded;
    form.querySelectorAll("button").forEach(button=>{button.disabled=!reviewDataReady||state.pending||state.recorded||state.retryAfter>reviewRenderId;});
    form.querySelector("[role='status']").textContent=state.message||(!reviewDataReady?"Reports are refreshing or unavailable. Your rationale is kept in this page.":"Unsent rationale stays in this page across report refreshes.");
  });
}
function captureReviewFocus(){
  const node=document.activeElement,form=node?.closest?.(".review-editor");
  return form&&node.tagName==="INPUT"?{key:form.dataset.reviewKey,start:node.selectionStart,end:node.selectionEnd,node}:null;
}
function restoreReviewFocus(saved){
  if(!saved||saved.node.isConnected||document.activeElement!==document.body)return;
  const form=Array.from(document.querySelectorAll(".review-editor")).find(node=>node.dataset.reviewKey===saved.key);
  const card=Array.from(document.querySelectorAll("[data-review-record]")).find(node=>node.dataset.reviewRecord===saved.key);
  const target=form?.querySelector("input")||card?.querySelector("strong")||document.querySelector(saved.key.startsWith("case:")?"#cases .columns>section:nth-child(2) h2":"#assistant h2");
  if(target){target.tabIndex=target.tagName==="INPUT"?0:-1;target.focus({preventScroll:true});if(form)target.setSelectionRange(saved.start,saved.end);else target.scrollIntoView({block:"center"});}
}
function reviewControls({key,path,label,options,announce,recordedMessage}){
  activeReviewKeys.add(key);
  if(!reviewEditors.has(key))reviewEditors.set(key,{value:"",pending:false,recorded:false,retryAfter:0,message:""});
  const state=reviewEditors.get(key);
  if(!state.pending&&state.retryAfter&&reviewRenderId>=state.retryAfter){state.retryAfter=0;state.message="Latest report still awaits review. Your rationale is ready to retry.";}
  const form=make("form","","review-editor");form.dataset.reviewKey=key;
  const fieldLabel=make("label",label),input=make("input","");input.required=true;input.maxLength=500;input.value=state.value;
  input.setAttribute("aria-label",label+" for "+key.replaceAll(":"," "));
  input.addEventListener("input",()=>{state.value=input.value;if(!state.pending&&!state.recorded&&!state.retryAfter)state.message="";syncReviewEditors();});fieldLabel.append(input);form.append(fieldLabel);
  options.forEach(([decision,text])=>{
    const button=make("button",text,"secondary");button.type="button";
    button.addEventListener("click",async()=>{
      if(!reviewDataReady||state.pending||state.recorded||state.retryAfter>reviewRenderId)return;
      if(!state.value.trim()){state.message="Enter a fictional rationale before choosing a decision.";syncReviewEditors();input.reportValidity();input.focus();return;}
      // Keep a stable, readable task anchor before disabling the focused action.
      // Existing refresh focus restoration follows this field to the result.
      if(document.activeElement===button)input.focus({preventScroll:true});
      const rationale=state.value;state.pending=true;state.message="Recording "+text+". Both decisions are paused.";syncReviewEditors();
      try{
        await api(path,{decision,rationale});state.recorded=true;state.message="Decision recorded by the local API; refreshing its state.";syncReviewEditors();
        announce(recordedMessage);await refresh();
      }catch(error){
        state.retryAfter=reviewReadId+1;state.message="Decision result unconfirmed. Your rationale was kept. Refresh reports before another decision.";
        announce(error.message+" Your rationale was kept; refresh reports before another decision.");
      }finally{
        state.pending=false;syncReviewEditors();if(!activeReviewKeys.has(key))reviewEditors.delete(key);
      }
    });form.append(button);
  });
  const status=make("p","","review-editor-status");status.setAttribute("role","status");status.setAttribute("aria-live","polite");form.append(status);
  form.addEventListener("submit",event=>event.preventDefault());return form;
}
function draftMessage(text){el("draft-feedback").textContent=text;}
function caseReviewMessage(text){el("case-review-feedback").textContent=text;}
function renderDrafts(data, cases, evaluation){
  const existing=el("draft-case").value;el("draft-case").replaceChildren();
  cases.forEach(c=>{const o=make("option",c.id+" · "+c.event_id);o.value=c.id;el("draft-case").append(o);});
  if(cases.some(c=>c.id===existing))el("draft-case").value=existing;
  el("draft-create").disabled=!cases.length;
  el("draft-list").replaceChildren();el("draft-decisions").replaceChildren();
  if(!data.drafts.length)el("draft-list").append(make("p","No evidence drafts yet."));
  data.drafts.forEach(d=>{
    const card=make("article","","case draft-card");card.dataset.reviewRecord="draft:"+d.case_id+":"+d.revision;
    card.append(make("strong",d.case_id+" · Revision "+d.revision),make("span",d.state,"badge"),make("p",d.body.summary||"Insufficient evidence"),make("small","Evidence: "+(d.body.evidence_refs.join(", ")||"None")),make("small","Provider: "+d.body.provider),make("p",d.body.uncertainty));
    if(d.body.governance)card.append(make("small","Evidence gate: "+d.body.governance.reason+" · "+d.body.governance.policy));
    if(d.state==="PENDING_DEMO")card.append(reviewControls({
      key:"draft:"+d.case_id+":"+d.revision,path:"/api/cases/"+encodeURIComponent(d.case_id)+"/drafts/"+d.revision+"/review",
      label:"Fictional draft review rationale",options:[["accepted_demo","Accept demo draft"],["returned_demo","Return demo draft"]],announce:draftMessage,recordedMessage:"Illustrative draft decision recorded."
    }));
    el("draft-list").append(card);
  });
  if(!data.decisions.length)el("draft-decisions").append(make("p","No draft decisions yet."));
  data.decisions.forEach(d=>el("draft-decisions").append(make("div",d.case_id+" · Revision "+d.revision+" · "+d.decision+" · "+d.rationale+" · "+d.at,"history-item")));
  el("evaluation-count").textContent=evaluation.passed+" / "+evaluation.total+" deterministic scenarios passed";
  el("evaluation-limitation").textContent=evaluation.limitation;
  fillRows("evaluation-rows",evaluation.scenarios.map(s=>({...s,result:s.passed?"Passed":"Failed"})),["scenario","expected","actual","result"]);
}
let cloudData=null;
function renderCloudRows(){
  if(!cloudData)return;
  const provider=el("cloud-provider").value, q=el("cloud-search").value.trim().toLowerCase();
  const rows=cloudData.resources.filter(r=>(!provider||r.provider===provider)&&(!q||[r.id,r.kind].some(v=>v.toLowerCase().includes(q))));
  fillRows("cloud-resources",rows,["id","provider","kind","owner","health","monthly_aed"]);
  el("cloud-count").textContent=rows.length+" of "+cloudData.resources.length+" generated resources";
}
function renderCloud(data){
  cloudData=data;const wrap=el("cloud-metrics");wrap.replaceChildren();
  [["Fictional resources",data.summary.resource_count],["Planning AED/month",data.summary.monthly_aed],["Live connections",data.summary.live_connections],...data.summary.providers.map(p=>[p.provider+" · planning AED/month",p.monthly_aed])].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));wrap.append(card);});
  renderCloudRows();
  fillRows("cloud-recovery",data.recovery_plans,["service","owner","target_rto_minutes","target_rpo_hours","evidence_status"]);
  fillRows("cloud-principles",data.principles,["topic","responsibility","status"]);
}
function renderOverview(inv, report){
  el("hero-assets").textContent=String(inv.assets.length);
  el("hero-events").textContent=String(inv.events.length);
  el("hero-cases").textContent=String(report.case_counts.IN_REVIEW);
  el("hero-status").setAttribute("aria-busy","false");el("hero-status").dataset.state="ready";
  const counts=inv.intake_counts;
  const segments=[["accepted","Accepted",counts.accepted],["duplicate","Duplicates",counts.duplicates],["rejected","Rejected",counts.rejected]];
  const total=segments.reduce((sum, item)=>sum+item[2],0);
  el("intake-total").textContent=total+" records";
  const legend=el("intake-legend");legend.replaceChildren();
  segments.forEach(([key,label,value])=>{
    el("intake-bar").querySelector("."+key).style.width=(total?value/total*100:0)+"%";
    const row=make("li",""), swatch=make("i","",key);swatch.setAttribute("aria-hidden","true");
    row.append(swatch,make("span",label+": "+value));legend.append(row);
  });
  const queue=el("queue-summary");queue.replaceChildren();
  [["In review","IN_REVIEW"],["Demo approved","APPROVED_DEMO"],["Demo returned","RETURNED_DEMO"]].forEach(([label,key])=>{
    const card=make("div","");card.append(make("strong",String(report.case_counts[key])),make("small",label));queue.append(card);
  });
}
function renderConnectors(data){
  const root=el("connector-summary");root.replaceChildren();
  [["Admitted batches",data.summary.admitted_batches+" / "+data.summary.provider_count],["Normalized records",data.summary.records],["Scenarios matched",data.summary.passed+" / "+data.summary.scenarios],["Live connections",data.live_connections]].forEach(([label,value])=>{
    const box=make("div","","report-item");box.append(make("small",label),make("strong",String(value)));root.append(box);
  });
  el("connector-scope").textContent=data.policy+" · Fictional reference: "+data.reference_at+" · "+data.limitation;
  fillRows("connector-batches",data.connectors,["provider","status","reason","record_count"]);
  fillRows("connector-inventory",data.inventory,["id","provider","kind","owner","observed_at"]);
  fillRows("connector-scenarios",data.scenarios.map(row=>({...row,result:row.passed?"Matched":"Mismatch"})),["scenario","expected","actual","reason","result"]);
}
function renderAIGovernance(data){
  const root=el("ai-summary");root.replaceChildren();
  [["Scenarios matched",data.summary.passed+" / "+data.summary.total],["Admitted drafts",data.summary.drafts],["Abstentions",data.summary.abstentions]].forEach(([label,value])=>{
    const box=make("div","","report-item");box.append(make("small",label),make("strong",String(value)));root.append(box);
  });
  fillRows("ai-scenarios",data.scenarios.map(row=>({...row,result:row.passed?"Matched":"Mismatch"})),["scenario","expected","actual","reason","result"]);
  el("ai-scope").textContent=data.provider+" · "+data.policy+" · "+data.limitation;
}
function renderIdentity(data){
  const root=el("identity-summary");root.replaceChildren();
  [["Scenarios matched",data.summary.passed+" / "+data.summary.total],["Allow examples",data.summary.allow],["Deny examples",data.summary.deny]].forEach(([label,value])=>{
    const item=make("div","","report-item");item.append(make("small",label),make("strong",String(value)));root.append(item);
  });
  fillRows("identity-roles",data.roles.map(r=>({...r,permissions:r.permissions.join(", ")})),["role","permissions"]);
  fillRows("identity-decisions",data.decisions.map(d=>({...d,result:d.passed?"Matched":"Mismatch"})),["scenario","actor","decision","reason","result"]);
  el("identity-scope").textContent=data.policy_version+" · "+data.scope;
}
let architectureData=null;
const architectureLabels={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed",not_approved:"Not approved"};
function architectureBadge(status){
  const badge=make("span",architectureLabels[status],"badge");
  badge.dataset.tone=status==="local_verified"?"complete":status==="not_approved"?"returned":status==="proposed"?"review":"neutral";
  return badge;
}
function renderArchitectureRows(){
  if(!architectureData)return;
  const domain=el("architecture-domain").value,status=el("architecture-status").value,q=el("architecture-search").value.trim().toLowerCase();
  const rows=architectureData.requirements.filter(r=>(!domain||r.domain===domain)&&(!status||r.status===status)&&(!q||[r.id,r.requirement,r.owner].some(v=>v.toLowerCase().includes(q))));
  const root=el("architecture-rows");root.replaceChildren();
  if(!rows.length)showEmpty(root,5,"No matching architecture requirements. Change the filters.");
  rows.forEach(r=>{
    const tr=make("tr",""), req=make("td",""), state=make("td","");
    req.append(make("strong",r.id),make("span",r.requirement));state.append(architectureBadge(r.status));
    tr.append(req,make("td",r.domain),make("td",r.owner),state,make("td",r.evidence_or_gate));root.append(tr);
  });
  el("architecture-count").textContent=rows.length+" of "+architectureData.summary.total+" architecture requirements";
}
let technologyStandardsData=null;
function renderStandardsCards(){
  if(!technologyStandardsData)return;
  const root=el("standards-cards"),filter=el("standards-filter").value;
  const rows=technologyStandardsData.standards.filter(r=>!filter||r.lifecycle===filter);
  const labels={maintain:"Maintain",modernize:"Modernize",evaluate:"Evaluate",retire_proposal:"Retirement proposal"};
  root.replaceChildren();
  rows.forEach(r=>{
    const card=make("article","","assessment-gate-card value-objective-card");
    card.append(make("h4",r.title),make("small",r.id+" · "+r.category),make("strong",labels[r.lifecycle]),make("small","Proposed only · No approved standard"),
      make("p",r.criteria),make("small","Proposed reviewer: "+r.review_owner),
      make("p","Invented debt impact / effort: "+r.debt_impact+" / "+r.debt_effort+" (1–3 each)"),
      make("small","ADR: "+r.decision+" · Gate: "+r.review_gate+" — "+r.review_gate_disposition),
      make("small","Requirements: "+r.requirement_evidence.map(x=>x.id+" ("+x.status+")").join(", ")),
      make("p",r.exception_requested?"Exception requested in example — pending review, not approved":"No example exception requested"));
    root.append(card);
  });
  el("standards-count").textContent=rows.length+" of "+technologyStandardsData.summary.standards+" proposals";
}
function renderTechnologyStandards(data){
  technologyStandardsData=data;const root=el("standards-summary"),s=data.summary;root.replaceChildren();
  [["Review proposals",s.standards],["Modernize / evaluate",s.modernize+s.evaluate],["Example exception requests",s.exception_requests],["Approved exceptions",s.approved_exceptions]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});
  el("standards-scope").textContent=data.scope;el("standards-debt-scope").textContent=data.debt_scope;
  el("standards-export").disabled=false;renderStandardsCards();
}
function invalidateTechnologyStandards(){
  technologyStandardsData=null;el("standards-export").disabled=true;
  for(const id of ["standards-summary","standards-cards"])el(id).replaceChildren();
  for(const id of ["standards-count","standards-debt-scope"])el(id).textContent="";
  el("standards-scope").textContent="Technology standards unavailable. Refresh local reports to retry.";
}
let servicePerformanceData=null;
function renderPerformanceServices(){
  if(!servicePerformanceData)return;
  const root=el("performance-services"),filter=el("performance-filter").value;
  const rows=servicePerformanceData.services.filter(r=>!filter||r.availability_state===filter);
  root.replaceChildren();
  const labels={within_example_target:"Within example target",below_example_target:"Below example target",unknown:"Unknown",review_example:"Example review threshold met",below_example_threshold:"Below example threshold",targets_met_example:"Tabletop targets met",target_gap_example:"Tabletop target gap",not_rehearsed:"Not rehearsed"};
  rows.forEach(r=>{
    const card=make("article","","assessment-gate-card value-objective-card"),a=r.acknowledgement_example_counts;
    const fmt=v=>v===null?"Unknown":v+"%";
    card.append(make("h4",r.service),make("small","Proposed owner: "+r.proposed_owner),make("p","Availability example / target"),make("strong",fmt(r.example_availability_pct)+" / "+r.availability_target_pct+"%"),make("small",labels[r.availability_state]+" · Not measured"),
      make("p","Demand / capacity example: "+fmt(r.example_demand_to_capacity_pct)),make("small",labels[r.capacity_state]),
      make("p","Acknowledgement target: "+r.acknowledgement_target_minutes+" min (example)"),make("small",a.within_example_target+" within · "+a.above_example_target+" above · "+a.unknown+" unknown"),
      make("p",labels[r.recovery_tabletop_outcome]+" · RTO "+r.rto_target_minutes+" / RPO "+r.rpo_target_minutes+" min (proposed)"),make("small","Proposed improvement: "+r.proposed_improvement));
    root.append(card);
  });
  el("performance-count").textContent=rows.length+" of "+servicePerformanceData.summary.services+" services";
}
function renderServicePerformance(data){
  servicePerformanceData=data;const root=el("performance-summary"),s=data.summary;root.replaceChildren();
  [["Service examples",s.services],["Availability gaps (example)",s.availability_gap_example],["Capacity review examples",s.capacity_review_examples],["Actual measurements",s.actual_measurements]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});
  el("performance-scope").textContent=data.scope;
  el("performance-calculation").textContent=data.calculation_scope+" Example capacity threshold: "+data.capacity_review_threshold_pct+"%.";
  el("performance-export").disabled=false;renderPerformanceServices();
}
function invalidateServicePerformance(){
  servicePerformanceData=null;el("performance-export").disabled=true;
  for(const id of ["performance-summary","performance-services"])el(id).replaceChildren();
  for(const id of ["performance-count","performance-calculation"])el(id).textContent="";
  el("performance-scope").textContent="Service performance report unavailable. Refresh local data to retry.";
}
let businessValueData=null;
function renderValueObjectives(){
  if(!businessValueData)return;
  const root=el("value-objectives"),q=el("value-search").value.trim().toLowerCase();
  const rows=businessValueData.objectives.filter(o=>[o.objective,o.metric,o.workstream,o.proposed_owner,o.workstream_id,...o.requirements.map(r=>r.id)].some(v=>v.toLowerCase().includes(q)));
  root.replaceChildren();
  rows.forEach(o=>{
    const card=make("article","","assessment-gate-card value-objective-card");
    const unit=o.unit==="percent"?"%":" days";
    card.append(make("h4",o.objective),make("p",o.metric),make("strong",o.example_baseline+unit+" → "+o.proposed_target+unit),make("small","Invented baseline → proposed target · Not measured"),
      make("p",o.measurement_plan),make("small","Proposed owner: "+o.proposed_owner),make("p","Decision: "+o.proposed_decision),
      make("small","Requirement references: "+o.requirements.map(r=>r.id+" ("+r.evidence_status+")").join(", ")),
      make("small","Review gates: "+o.gate_ids.join(", ")),
      make("small","Fictional risk links: "+(o.fictional_risk_refs.map(r=>r.id+" · "+r.title+" ("+r.band+")").join("; ")||"No direct requirement overlap")));
    root.append(card);
  });
  el("value-count").textContent=rows.length+" of "+businessValueData.summary.objectives+" objectives";
}
function renderBusinessValue(data){
  businessValueData=data;const root=el("value-summary"),s=data.summary;root.replaceChildren();
  [["Business objectives",s.objectives],["Planning scenarios",s.scenarios],["Measured KPIs",s.measured_kpis],["Budget approval","Not approved"]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});
  el("value-scope").textContent=data.scope;el("value-calculation").textContent=data.calculation_scope;
  const money=v=>new Intl.NumberFormat("en-AE",{maximumFractionDigits:0}).format(v);
  fillRows("value-scenarios",data.scenarios.map(v=>({name:v.name,initial:money(v.initial_example_cost_aed),operating:money(v.example_annual_operating_cost_aed),gross:money(v.example_annual_gross_benefit_aed),tco:money(v.example_year_one_tco_aed),net:money(v.example_year_one_net_value_aed),roi:v.example_roi_pct+"%"})),["name","initial","operating","gross","tco","net","roi"]);
  el("value-export").disabled=false;renderValueObjectives();
}
function invalidateBusinessValue(){
  businessValueData=null;el("value-export").disabled=true;
  for(const id of ["value-summary","value-objectives","value-scenarios"])el(id).replaceChildren();
  for(const id of ["value-count","value-calculation"])el(id).textContent="";
  el("value-scope").textContent="Business value report unavailable. Refresh local data to retry.";
}
let deliveryPlanData=null;
function renderDeliveryGates(){
  if(!deliveryPlanData)return;
  const q=el("delivery-search").value.trim().toLowerCase(),root=el("delivery-gates");
  root.replaceChildren();
  const rows=deliveryPlanData.work_packages.filter(r=>[r.gate,r.workstream,r.proposed_owner,r.status,...r.requirement_ids].some(v=>v.toLowerCase().includes(q)));
  rows.forEach(r=>{
    const card=make("article","","assessment-gate-card delivery-gate-card");
    card.append(make("h4",r.gate+" · "+r.workstream),make("p",r.status,"delivery-gate-state"),
      make("small","Proposed owner: "+r.proposed_owner),
      make("small","Review order: "+(r.predecessor_gate?"after "+r.predecessor_gate:"starting gate")),
      make("p",r.example_low_days+"–"+r.example_high_days+" example person-days"),
      make("small",r.linked_requirements+" linked requirements · "+r.proposed_requirements+" proposed"),
      make("p","Exit artifact: "+r.exit_artifact));
    root.append(card);
  });
  el("delivery-count").textContent=rows.length+" of "+deliveryPlanData.summary.gates+" work packages";
}
function renderDeliveryPlan(data){
  deliveryPlanData=data;
  const root=el("delivery-summary"),s=data.summary,c=data.existing_fictional_cloud_costs;root.replaceChildren();
  [["Review gates",s.gates],["Linked requirements",s.requirements],["Proposed requirements",s.proposed],["Illustrative person-days",s.example_low_days+"–"+s.example_high_days]].forEach(([label,value])=>{
    const item=make("div","","report-item");item.append(make("small",label),make("strong",String(value)));root.append(item);
  });
  el("delivery-scope").textContent=data.scope;
  el("delivery-order").textContent=data.review_order_scope;
  el("delivery-exclusions").textContent="Excluded: "+c.excludes+". No actual cloud bills or authorized spending.";
  const costs=c.providers.map(p=>[p.provider,p.example_cost,p.example_envelope,p.example_envelope-p.example_cost]);
  costs.push(["Total",c.total_cost,c.total_envelope,c.envelope_minus_cost]);
  const table=el("delivery-costs");table.replaceChildren();
  costs.forEach(row=>{const tr=make("tr","");row.forEach(v=>tr.append(make("td",String(v))));table.append(tr);});
  el("delivery-export").disabled=false;renderDeliveryGates();
}
function invalidateDeliveryPlan(){
  deliveryPlanData=null;el("delivery-export").disabled=true;
  for(const id of ["delivery-summary","delivery-gates","delivery-costs"])el(id).replaceChildren();
  for(const id of ["delivery-count","delivery-order","delivery-exclusions"])el(id).textContent="";
  el("delivery-scope").textContent="Delivery plan unavailable. Refresh local reports to retry.";
}
let assessmentData=null;
function renderAssessmentRows(){
  if(!assessmentData)return;
  const category=el("assessment-category").value,gate=el("assessment-gate").value,q=el("assessment-search").value.trim().toLowerCase();
  const rows=assessmentData.requirements.filter(r=>(!category||r.evidence_status===category)&&(!gate||r.review_gate===gate)&&(!q||[r.id,r.domain,r.requirement,r.proposed_review_owner,r.review_criterion].some(v=>v.toLowerCase().includes(q))));
  const root=el("assessment-rows");root.replaceChildren();
  if(!rows.length)showEmpty(root,6,"No matching review requirements. Change the filters.");
  const labels={L:"local_verified",R:"rehearsal_only",P:"proposed"};
  rows.forEach(r=>{
    const tr=make("tr",""), req=make("td",""), state=make("td",""), next=make("td",""), refs=make("td","");
    req.append(make("strong",r.id+" · "+r.domain),make("span",r.requirement));
    state.append(architectureBadge(labels[r.evidence_status]));
    next.append(make("strong",r.review_gate),make("span",r.review_criterion));
    if(r.evidence_refs.length)r.evidence_refs.forEach(ref=>refs.append(make("small",ref)));
    else refs.append(make("small",r.source_next_gate||"No implementation evidence"));
    tr.append(req,state,make("td",r.proposed_review_owner),next,refs,make("td","Not assessed"));root.append(tr);
  });
  el("assessment-count").textContent=rows.length+" of "+assessmentData.summary.requirements+" review requirements";
}
function renderAssessment(data){
  assessmentData=data;
  const summary=el("assessment-summary");summary.replaceChildren();
  const values=[["Requirements",data.summary.requirements],["Proposed",data.summary.proposed],["Independent outcomes unassessed",data.summary.independent_not_assessed],["Production approval","Not approved"]];
  values.forEach(([label,value])=>{const item=make("div","","report-item");item.append(make("small",label),make("strong",String(value)));summary.append(item);});
  const select=el("assessment-gate"),previous=select.value,root=el("assessment-gates");root.replaceChildren();select.replaceChildren();
  const all=make("option","All gates");all.value="";select.append(all);
  data.gates.forEach(g=>{
    const opt=make("option",g.id+" · "+g.title);opt.value=g.id;select.append(opt);
    const card=make("article","","assessment-gate-card");
    card.append(make("h4",g.id+" · "+g.title),make("p",g.disposition),make("small","Proposed owner: "+g.proposed_owner),make("small",g.linked_requirements+" linked requirements"));root.append(card);
  });
  if(data.gates.some(g=>g.id===previous))select.value=previous;
  el("assessment-scope").textContent=data.scope+" Source snapshot: "+data.source_revision.slice(0,7)+".";
  el("assessment-export").disabled=false;
  renderAssessmentRows();
}
function invalidateAssessment(){
  assessmentData=null;el("assessment-export").disabled=true;
  for(const id of ["assessment-summary","assessment-gates","assessment-rows"])el(id).replaceChildren();
  el("assessment-count").textContent="";
  el("assessment-scope").textContent="Assessment register unavailable. Refresh local reports to retry.";
}
function renderPortfolioOverview({architecture,architectureMap,grc,itsm,finops,dataGovernance,aiGovernance,continuity}){
  const root=el("portfolio-metrics");root.replaceChildren();
  const cards=[
    ["Architecture domains",architectureMap.summary.domains,"#architecture-map","Conceptual responsibilities"],
    ["Requirement references",architecture.summary.total,"#architecture","Evidence categories, not approval"],
    ["Fictional risks",grc.summary.risks,"#grc","Invented ratings"],
    ["Service catalog entries",itsm.summary.services,"#itsm","Proposed ownership"],
    ["Cloud resource examples",finops.summary.resources,"#finops","No connected accounts"],
    ["Data catalog entries",dataGovernance.summary.catalog_entries,"#data-governance","Fictional metadata"],
    ["Deterministic AI checks",aiGovernance.summary.passed+"/"+aiGovernance.summary.total,"#ai-governance","Not model accuracy"],
    ["Continuity examples",continuity.services.length,"#continuity","Invented tabletop inputs"]
  ];
  cards.forEach(([label,value,href,note],index)=>{
    const card=make("a","","portfolio-metric");card.href=href;card.dataset.code=["AR","RQ","RK","SV","CL","DG","AI","BC"][index];card.append(make("small",label),make("strong",String(value)),make("span",note));root.append(card);
  });
  el("portfolio-status").textContent="Local fictional reports loaded. Production release has not been approved.";
}
function invalidatePortfolioOverview(){
  for(const id of ["hero-assets","hero-events","hero-cases"])el(id).textContent="\u2014";
  el("hero-status").setAttribute("aria-busy","false");el("hero-status").dataset.state="unavailable";
  el("portfolio-metrics").replaceChildren();
  el("portfolio-status").textContent="Current portfolio metrics unavailable. Refresh local reports to retry.";
}
function renderFinops(data){
  const money=value=>new Intl.NumberFormat("en-AE",{style:"currency",currency:"AED",maximumFractionDigits:0}).format(value);
  const labels={review_example:"Review example",no_threshold_flag:"No threshold flag",unknown:"Unknown"};
  const s=data.summary,root=el("finops-summary");root.replaceChildren();
  [["Monthly example cost",money(s.monthly_example_aed)],["Monthly example budget",money(s.monthly_example_budget_aed)],["Budget minus cost",money(s.difference_aed)],["Above-budget providers",s.above_example_budget_count],["Review examples",s.review_counts.review_example],["Unknown utilization",s.review_counts.unknown]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});
  el("finops-scope").textContent=data.scope+" Reference date: "+data.as_of;
  const cards=el("finops-providers");cards.replaceChildren();
  data.providers.forEach(p=>{
    const card=make("article","","executive-scenario"),bar=make("div","","executive-bar"),segment=make("span","");
    segment.style.width=Math.min(100,100*p.monthly_example_aed/p.monthly_example_budget_aed)+"%";bar.setAttribute("aria-hidden","true");bar.append(segment);
    if(p.difference_aed<0)card.dataset.over="true";
    card.append(make("h4",p.provider),make("strong",money(p.monthly_example_aed)),bar,make("p",money(p.monthly_example_budget_aed)+" example budget"),make("small",p.difference_aed<0?money(-p.difference_aed)+" above example budget":money(p.difference_aed)+" below or equal to example budget"));cards.append(card);
  });
  fillRows("finops-owners",data.owners,["owner","monthly_example_aed"]);
  el("finops-threshold").textContent="Invented threshold: below "+data.illustrative_threshold_pct+"% creates a review example. Not evidence of waste or a resource change recommendation.";
  fillRows("finops-resources",data.resources.map(r=>({...r,example_utilization_pct:r.example_utilization_pct===null?"Not supplied":r.example_utilization_pct,review:labels[r.review_status]})),["resource_id","provider","owner","monthly_example_aed","example_utilization_pct","review"]);
}
function invalidateFinops(){
  for(const id of ["finops-summary","finops-providers","finops-owners","finops-resources"])el(id).replaceChildren();
  el("finops-scope").textContent="FinOps report unavailable. Refresh local data to retry.";
  el("finops-threshold").textContent="";
}
function renderDataGovernance(data){
  const statuses={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed"};
  const quality={counts_match_example:"Counts match (example)",review_example:"Review example",unknown:"Unknown"};
  const metrics=(id,values)=>{const root=el(id);root.replaceChildren();values.forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});};
  const s=data.summary, ai=data.ai_assurance, contract=ai.deterministic_contract;
  metrics("data-governance-summary",[["Catalog entries",s.catalog_entries],["Counts match (example)",s.quality_counts.counts_match_example],["Review examples",s.quality_counts.review_example],["Unknown",s.quality_counts.unknown],["Retention proposals",s.retention_proposals],["Conceptual links",s.conceptual_links]]);
  el("data-governance-scope").textContent=data.scope+" Reference date: "+data.as_of;
  fillRows("data-catalog-rows",data.catalog.map(r=>({dataset:r.id+" · "+r.name,owner:r.owner,classification:r.classification_label,sample:r.sample?[r.sample.total,r.sample.complete,r.sample.distinct].join(" / "):"Not supplied",quality:quality[r.quality_outcome],retention:r.retention_days===null?"Not supplied":r.retention_days+" days (proposed only)",refs:r.evidence.map(e=>e.id+" ("+statuses[e.status]+")").join("; ")})),["dataset","owner","classification","sample","quality","retention","refs"]);
  fillRows("data-lineage-rows",data.catalog.map(r=>({dataset:r.id+" · "+r.name,parents:r.parents.join(", ")||"None declared"})),["dataset","parents"]);
  metrics("data-ai-summary",[["Deterministic checks",contract.total],["Checks passed",contract.passed],["Abstention examples",contract.abstentions]]);
  el("data-ai-scope").textContent=ai.provider+" · "+ai.limitation+" Approved-model evaluation: "+statuses[ai.model_quality_status]+".";
}
function invalidateDataGovernance(){
  for(const id of ["data-governance-summary","data-catalog-rows","data-lineage-rows","data-ai-summary"])el(id).replaceChildren();
  el("data-governance-scope").textContent="Data governance report unavailable. Refresh local data to retry.";
  el("data-ai-scope").textContent="";
}
function renderItsm(data){
  const outcomes={within_example_target:"Within example target",above_example_target:"Above example target",unknown:"Unknown"};
  const gates={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed",not_approved:"Not approved"};
  const s=data.summary, root=el("itsm-summary");root.replaceChildren();
  [["Fictional services",s.services],["Review examples",s.review_examples],["Within example target",s.outcomes.within_example_target],["Above example target",s.outcomes.above_example_target],["Unknown",s.outcomes.unknown],["Change examples",s.change_examples]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));root.append(card);});
  el("itsm-scope").textContent=data.scope+" Reference date: "+data.as_of;
  fillRows("itsm-services",data.services,["service","owner","example_ack_minutes","support_window"]);
  fillRows("itsm-reviews",data.reviews.map(r=>({record:r.id+" · "+r.topic,service:r.service,kind:r.kind,elapsed:(r.example_elapsed_minutes===null?"Not supplied":String(r.example_elapsed_minutes))+" / "+r.example_target_minutes,outcome:outcomes[r.outcome],state:r.state})),["record","service","kind","elapsed","outcome","state"]);
  fillRows("itsm-changes",data.changes.map(c=>({record:c.id+" · "+c.topic,service:c.service,gate:c.gate_id+" ("+gates[c.gate_status]+")",decision:c.decision+" · No authorization"})),["record","service","gate","decision"]);
}
function invalidateItsm(){
  for(const id of ["itsm-summary","itsm-services","itsm-reviews","itsm-changes"])el(id).replaceChildren();
  el("itsm-scope").textContent="Service management report unavailable. Refresh local data to retry.";
}
function renderExecutivePlan(data){
  const money=value=>new Intl.NumberFormat("en-AE",{style:"currency",currency:"AED",maximumFractionDigits:0}).format(value);
  const statuses={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed",not_approved:"Not approved"};
  const summary=el("executive-summary");summary.replaceChildren();
  [["Illustrative envelope",money(data.illustrative_envelope)],["All workstreams",money(data.summary.all_workstreams_cost_aed)],["Proposed decisions",data.summary.proposed_decisions]].forEach(([label,value])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));summary.append(card);});
  el("executive-scope").textContent=data.scope+" Reference date: "+data.as_of;
  const scenarios=el("executive-scenarios");scenarios.replaceChildren();
  data.scenarios.forEach(s=>{
    const card=make("article","","executive-scenario"), ratio=s.illustrative_cost_aed/data.illustrative_envelope;
    const bar=make("div","","executive-bar"), segment=make("span","");segment.style.width=Math.min(100,ratio*100)+"%";bar.setAttribute("aria-hidden","true");bar.append(segment);
    card.append(make("h4",s.name),make("strong",money(s.illustrative_cost_aed)),bar,make("p",s.envelope_difference_aed>=0?money(s.envelope_difference_aed)+" below or equal to example envelope":money(-s.envelope_difference_aed)+" above example envelope"),make("small",s.workstream_ids.length+" proposed workstreams · Not approved"));
    if(ratio>1)card.dataset.over="true";scenarios.append(card);
  });
  const links=items=>items.map(i=>i.id+" ("+statuses[i.status]+")").join("; ");
  fillRows("executive-rows",data.workstreams.map(w=>({title:w.id+" · "+w.title,window:w.window,owner:w.owner,cost:money(w.cost_aed),decision:w.decision+" (proposed only)",requirements:links(w.requirement_evidence),gates:links(w.gate_evidence)})),["title","window","owner","cost","decision","requirements","gates"]);
}
function invalidateExecutivePlan(){
  for(const id of ["executive-summary","executive-scenarios","executive-rows"])el(id).replaceChildren();
  el("executive-scope").textContent="Executive planning report unavailable. Refresh local data to retry.";
}
let mapSelected="Cloud";
function renderArchitectureMap(data){
  const summary=el("map-summary");summary.replaceChildren();
  [["Responsibility groups",data.summary.groups],["Architecture domains",data.summary.domains],["Documented requirements",data.summary.total]].forEach(([label,count])=>{const item=make("div","","report-item");item.append(make("small",label),make("strong",String(count)));summary.append(item);});
  el("map-scope").textContent=data.scope;
  const root=el("map-groups");root.replaceChildren();
  const all=data.groups.flatMap(group=>group.domains);
  const statusLabels={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed"};
  const destinations={"Cloud":"#cloud","Physical security":"#service-lifecycle","EUC":"#service-lifecycle","Cyber governance":"#grc","Identity":"#identity","AI":"#ai-governance","Data":"#inventory","Governance":"#grc","Enterprise":"#architecture","Operations":"#continuity","UX":"#overview"};
  function select(node){
    mapSelected=node.domain;
    root.querySelectorAll("button[data-domain]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.domain===node.domain)));
    el("map-detail-title").textContent=node.title;
    el("map-related-link").href=destinations[node.domain]||"#architecture";
    el("map-detail-status").textContent=node.counts.total+" requirements · "+node.counts.local_verified+" local verified · "+node.counts.rehearsal_only+" rehearsal only · "+node.counts.proposed+" proposed";
    fillRows("map-detail-rows",node.requirements.map(r=>({requirement:r.id+" · "+r.description,owner:r.owner,status:statusLabels[r.status],evidence:r.evidence_or_gate})),["requirement","owner","status","evidence"]);
  }
  data.groups.forEach(group=>{
    const layer=make("div","","map-layer"), grid=make("div","","map-node-grid");
    layer.append(make("h3",group.title),grid);
    group.domains.forEach(node=>{
      const b=make("button","","map-node");b.type="button";b.dataset.domain=node.domain;b.setAttribute("aria-pressed","false");
      b.append(make("strong",node.title),make("small",node.counts.total+" requirements"),make("span",node.counts.local_verified+" verified · "+node.counts.rehearsal_only+" rehearsal · "+node.counts.proposed+" proposed","map-node-status"));
      b.addEventListener("click",()=>select(node));grid.append(b);
    });root.append(layer);
  });
  select(all.find(node=>node.domain===mapSelected)||all[0]);
}
function invalidateArchitectureMap(){
  for(const id of ["map-summary","map-groups","map-detail-rows"])el(id).replaceChildren();
  el("map-scope").textContent="Architecture map unavailable. Refresh local data to retry.";
  el("map-detail-title").textContent="Domain details";
  el("map-related-link").href="#architecture";
  el("map-detail-status").textContent="No current domain data.";
}
function renderGrc(data){
  const labels={low:"Low",moderate:"Moderate",high:"High",very_high:"Very high"};
  const statuses={local_verified:"Local verified",rehearsal_only:"Rehearsal only",proposed:"Proposed"};
  const summary=el("grc-summary");summary.replaceChildren();
  const s=data.summary;
  [["Fictional risks",s.risks],["High / very high examples",s.band_counts.high+s.band_counts.very_high],["Internal control links",s.linked_controls],["Architecture references",s.linked_requirements],["Proposed references",s.linked_requirement_status_counts.proposed]].forEach(([label,count])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(count)));summary.append(card);});
  el("grc-scope").textContent=data.scope+" Reference date: "+data.as_of;
  const root=el("grc-heatmap");root.replaceChildren();
  for(let impact=5;impact>=1;impact--){
    const tr=make("tr","");const heading=make("th",String(impact));heading.scope="row";tr.append(heading);
    data.heatmap.filter(c=>c.impact===impact).forEach(c=>{
      const td=make("td","","grc-cell "+c.band);td.append(make("strong",String(c.count)),make("small",labels[c.band]));td.setAttribute("aria-label",c.count+" fictional risks; "+labels[c.band]);tr.append(td);
    });root.append(tr);
  }
  const rows=data.risks.map(r=>({risk:r.id+" · "+r.title,domain:r.domain,rating:r.score+" · "+labels[r.band],control:r.control+" · "+r.control_title,owner:r.control_owner,status:r.control_status,links:r.architecture_links.map(l=>l.id+" ("+statuses[l.status]+")").join("; "),review:r.review}));
  fillRows("grc-rows",rows,["risk","domain","rating","control","owner","status","links","review"]);
}
function renderContinuity(data){
  const labels={targets_met_example:"Targets met (example)",target_gap_example:"Target gap (example)",not_rehearsed:"Not rehearsed"};
  const summary=el("continuity-summary");summary.replaceChildren();
  [["Targets met (example)",data.summary.targets_met_example],["Target gaps (example)",data.summary.target_gap_example],["Not rehearsed",data.summary.not_rehearsed]].forEach(([label,count])=>{const card=make("div","","report-item");card.append(make("small",label),make("strong",String(count)));summary.append(card);});
  el("continuity-scope").textContent=data.scope+" Reference date: "+data.as_of;
  const names=Object.fromEntries(data.services.map(s=>[s.id,s.service]));
  const rows=data.services.map(s=>({service:s.service,owner:s.owner,impact:s.impact,dependencies:s.dependencies.map(d=>names[d]).join(", ")||"None in example",rto:s.rto_minutes,rpo:s.rpo_minutes,example:s.exercise?s.exercise.elapsed_minutes+" / "+s.exercise.loss_minutes:"Not supplied",backup:s.backup_evidence,outcome:labels[s.outcome],review:s.dependency_review_suggested?"Suggested":"Not suggested"}));
  fillRows("continuity-rows",rows,["service","owner","impact","dependencies","rto","rpo","example","backup","outcome","review"]);
}
function renderServiceLifecycle(data){
  const domains={end_user_computing:"End-user computing",facilities:"Facilities / physical security"};
  const labels={fresh:"Fresh",stale:"Stale",unavailable:"Unavailable",unknown:"Unknown",not_applicable:"Not applicable",active:"Active",retired:"Retired",recorded:"Recorded",review_due:"Review due"};
  const overall=data.overall, summary=el("lifecycle-summary");
  summary.replaceChildren();
  [["Fictional records",overall.records],["Active",overall.lifecycle_counts.active],["Retired",overall.lifecycle_counts.retired],["Lifecycle unknown",overall.lifecycle_counts.unknown],["Suggested owner reviews",overall.owner_review_suggested]].forEach(([label,value])=>{
    const card=make("div","","report-item");card.append(make("small",label),make("strong",String(value)));summary.append(card);
  });
  el("lifecycle-scope").textContent="Fixed reference time: "+data.as_of+" · Illustrative freshness window: "+data.illustrative_freshness_hours+" hours. "+data.scope+" No production approval.";
  const rows=Object.entries(data.by_domain).map(([domain,counts])=>({domain:domains[domain],records:counts.records,...counts.freshness_counts,reviews:counts.owner_review_suggested}));
  fillRows("lifecycle-domains",rows,["domain","records","fresh","stale","unavailable","unknown","not_applicable","reviews"]);
  const records=data.records.map(r=>({asset:r.asset_id,domain:domains[r.domain],owner:r.owner_group,lifecycle:labels[r.lifecycle],declared:labels[r.declared_evidence],freshness:labels[r.freshness],review:r.owner_review_suggested?"Suggested":"Not suggested"}));
  fillRows("lifecycle-records",records,["asset","domain","owner","lifecycle","declared","freshness","review"]);
}
function renderArchitecture(data){
  architectureData=data;
  const summary=el("architecture-summary");summary.replaceChildren();
  [["Requirements",data.summary.total],["Local verified",data.summary.local_verified],["Rehearsal only",data.summary.rehearsal_only],["Proposed",data.summary.proposed]].forEach(([label,value])=>{
    const item=make("div","","report-item");item.append(make("small",label),make("strong",String(value)));summary.append(item);
  });
  const domainSelect=el("architecture-domain"), previous=domainSelect.value;
  domainSelect.replaceChildren();const all=make("option","All domains");all.value="";domainSelect.append(all);
  const domains=el("architecture-domains");domains.replaceChildren();
  data.domains.forEach(d=>{
    const option=make("option",d.domain);option.value=d.domain;domainSelect.append(option);
    const card=make("article","","architecture-domain"),bar=make("div","","architecture-bar");
    bar.setAttribute("aria-hidden","true");
    ["local_verified","rehearsal_only","proposed"].forEach(k=>{const segment=make("span","",k);segment.style.width=(d.total?100*d[k]/d.total:0)+"%";bar.append(segment);});
    card.append(make("strong",d.domain+" — "+d.total+" requirements"),bar,make("small",d.local_verified+" local verified · "+d.rehearsal_only+" rehearsal · "+d.proposed+" proposed"));domains.append(card);
  });
  if(data.domains.some(d=>d.domain===previous))domainSelect.value=previous;
  renderArchitectureRows();
  const gates=el("architecture-gates");gates.replaceChildren();
  data.gates.forEach(g=>{
    const tr=make("tr",""), state=make("td","");state.append(architectureBadge(g.status));
    tr.append(make("td",g.id+" · "+g.title),make("td",g.owner),state,make("td",g.evidence));gates.append(tr);
  });
  el("architecture-scope").textContent=data.scope+" Production release: not approved.";
  el("architecture-export").disabled=false;
}
function invalidateArchitecture(){
  architectureData=null;el("architecture-export").disabled=true;
  for(const id of ["architecture-summary","architecture-domains","architecture-rows","architecture-gates"])el(id).replaceChildren();
  el("architecture-count").textContent="";
  el("architecture-scope").textContent="Architecture register unavailable. Refresh local data.";
}
function markNavigation(){
  const active=location.hash||"#overview";
  let label=active==="#overview"?"Architecture overview":null;
  document.querySelectorAll("nav a").forEach(link=>{
    if(link.getAttribute("href")===active){
      link.setAttribute("aria-current","location");
      if(!label)label=link.textContent.trim();
    }else link.removeAttribute("aria-current");
  });
  const target=el(active.slice(1));
  if(!label&&target)label=target.querySelector("h2,h3")?.textContent.trim();
  label=label||"Architecture workspace";
  el("workspace-location").textContent=label;
  el("workspace-return").hidden=active==="#overview";
  document.title=label+" | SecureCloud AI";
  measureWorkspaceBar();
}
function measureWorkspaceBar(){
  const height=Math.ceil(document.querySelector(".topbar").getBoundingClientRect().height);
  document.body.style.setProperty("--workspace-bar-height",height+"px");
}
window.addEventListener("hashchange",markNavigation);markNavigation();
const navigationToggle=el("navigation-toggle");
const navigation=el("workspace-navigation");
const narrowViewport=window.matchMedia("(max-width: 850px)");
function setNavigation(open){
  navigation.hidden=!open;
  navigationToggle.setAttribute("aria-expanded",String(open));
  navigationToggle.textContent=open?"Hide navigation":"Show navigation";
}
function syncNavigation(){
  if(narrowViewport.matches){
    navigationToggle.hidden=false;
    if(navigation.contains(document.activeElement)) navigationToggle.focus();
    setNavigation(false);
  }else{
    setNavigation(true);
    if(document.activeElement===navigationToggle){
      const active=navigation.querySelector('[aria-current="location"]:not([hidden])')||navigation.querySelector("a:not([hidden])")||el("navigation-search");
      active?.focus();
    }
    navigationToggle.hidden=true;
  }
}
navigationToggle.addEventListener("click",()=>setNavigation(navigation.hidden));
navigation.addEventListener("keydown",event=>{
  if(event.key==="Escape"&&narrowViewport.matches&&!navigation.hidden){
    event.preventDefault();setNavigation(false);navigationToggle.focus();
  }
});
navigationToggle.addEventListener("keydown",event=>{
  if(event.key==="Escape"&&narrowViewport.matches&&!navigation.hidden){
    event.preventDefault();setNavigation(false);
  }
});
function navigateWorkspace(event,link){
  // Preserve modified clicks, downloads, named targets and any earlier handler.
  if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
  if(link.hasAttribute("download")||(link.target&&link.target!=="_self"))return;
  const href=link.getAttribute("href");
  if(!href?.startsWith("#"))return;
  const target=el(href.slice(1));
  if(!target)return;
  event.preventDefault();
  if(location.hash!==href)history.pushState(null,"",href);
  if(narrowViewport.matches)setNavigation(false);
  markNavigation();
  const heading=target.id==="overview"?target:(target.querySelector("h2,h3")||target);
  heading.tabIndex=-1;
  heading.focus({preventScroll:true});
  target.scrollIntoView({block:"start"});
}
document.addEventListener("click",event=>{
  const link=event.target.closest?.('a[href^="#"]');
  if(link)navigateWorkspace(event,link);
});
// Header wrapping varies by destination and viewport; keep anchors clear of it.
document.body.classList.add("context-navigation-ready");
if(typeof ResizeObserver!=="undefined"){
  new ResizeObserver(measureWorkspaceBar).observe(document.querySelector(".topbar"));
}else window.addEventListener("resize",measureWorkspaceBar);
measureWorkspaceBar();
narrowViewport.addEventListener("change",syncNavigation);
syncNavigation();
let refreshQueue=Promise.resolve();
function refresh(){
  refreshQueue=refreshQueue.then(loadWorkspace).finally(()=>{el("refresh").disabled=false;});
  return refreshQueue;
}
async function loadWorkspace() {
  const readId=++reviewReadId;reviewDataReady=false;syncReviewEditors();
  el("hero-status").setAttribute("aria-busy","true");el("hero-status").dataset.state="loading";
  evidenceState=currentEvents.length?"refreshing":"loading";renderEvents();renderEvidenceContext();
  el("refresh").disabled=true;el("health").dataset.state="loading";el("health").textContent="Refreshing local API";
  try {
    const [h, inv, data, workspace, report, drafts, evaluation, cloud, identity, aiGovernance, connectors, architecture, lifecycle, continuity, grc, architectureMap, executivePlan, itsm, dataGovernance, finops, assessment, deliveryPlan, businessValue, performance, standards]=await Promise.all([api("/api/health"),api("/api/inventory"),api("/api/cases"),api("/api/workspace"),api("/api/report"),api("/api/drafts"),api("/api/evaluation"),api("/api/cloud"),api("/api/identity"),api("/api/ai-governance"),api("/api/cloud-connectors"),api("/api/architecture-governance"),api("/api/service-lifecycle"),api("/api/continuity"),api("/api/grc"),api("/api/architecture-map"),api("/api/executive-plan"),api("/api/itsm"),api("/api/data-governance"),api("/api/finops"),api("/api/architecture-assessment"),api("/api/delivery-plan"),api("/api/business-value"),api("/api/service-performance"),api("/api/technology-standards")]);
    el("health").textContent=h.status==="available"?"Local API available":"Unavailable";
    el("health").dataset.state=h.status==="available"?"available":"error";
    const reviewFocus=captureReviewFocus();reviewRenderId=readId;reviewDataReady=true;activeReviewKeys=new Set();
    el("workspace-error").hidden=true;renderOverview(inv,report);
    el("assets-count").textContent=inv.assets.length;
    el("events-count").textContent=inv.intake_counts.accepted;
    el("duplicates-count").textContent=inv.intake_counts.duplicates;
    el("reject-count").textContent=inv.intake_counts.rejected;
    const selection=el("event-select").value;el("event-select").replaceChildren();
    inv.events.forEach(e=>{const opt=make("option",e.event_id+" · "+e.category);opt.value=e.event_id;el("event-select").append(opt);});
    if(inv.events.some(e=>e.event_id===selection))el("event-select").value=selection;
    currentEvents=inv.events;evidenceState="ready";renderEvents();renderEvidenceContext();renderNoteCount();renderWorkspace(workspace,inv,report);renderDrafts(drafts,data.cases,evaluation);renderCloud(cloud);renderIdentity(identity);renderAIGovernance(aiGovernance);renderConnectors(connectors);renderArchitecture(architecture);renderServiceLifecycle(lifecycle);renderContinuity(continuity);renderGrc(grc);renderArchitectureMap(architectureMap);renderExecutivePlan(executivePlan);renderItsm(itsm);renderDataGovernance(dataGovernance);renderFinops(finops);renderAssessment(assessment);renderDeliveryPlan(deliveryPlan);renderBusinessValue(businessValue);renderServicePerformance(performance);renderTechnologyStandards(standards);renderPortfolioOverview({architecture,architectureMap,grc,itsm,finops,dataGovernance,aiGovernance,continuity});
    el("case-list").replaceChildren(); el("history-list").replaceChildren();
    if(!data.cases.length)el("case-list").append(make("p","No demo cases yet."));
    data.cases.forEach(c=>{
      const card=make("article","","case");card.dataset.reviewRecord="case:"+c.id; card.append(make("strong",c.id),make("small",c.event_id),make("span",c.state,"badge"),make("p",c.note));
      if(c.state==="IN_REVIEW")card.append(reviewControls({
        key:"case:"+c.id,path:"/api/cases/"+encodeURIComponent(c.id)+"/demo-review",label:"Fictional review rationale",
        options:[["approved","Approve demo"],["returned","Return demo"]],announce:text=>caseReviewMessage(c.id+" \u00b7 "+text),recordedMessage:"Demo decision recorded."
      }));
      el("case-list").append(card);
    });
    if(!data.history.length)el("history-list").append(make("p","No demo history yet."));
    data.history.forEach(h=>el("history-list").append(make("div",h.case_id+" · "+h.kind+" · "+h.detail+" · "+h.at,"history-item")));
    for(const [key,state] of reviewEditors)if(!activeReviewKeys.has(key)&&!state.pending)reviewEditors.delete(key);
    syncReviewEditors();restoreReviewFocus(reviewFocus);
  }catch(e){
    reviewDataReady=false;syncReviewEditors();
    evidenceState=currentEvents.length?"stale":"unavailable";renderEvents();renderEvidenceContext();
    el("health").textContent="Local API unavailable";el("health").dataset.state="error";
    el("export").disabled=true;currentReport=null;invalidateArchitecture();invalidateArchitectureMap();invalidateExecutivePlan();invalidateItsm();invalidateDataGovernance();invalidateFinops();invalidateAssessment();invalidateDeliveryPlan();invalidateBusinessValue();invalidateServicePerformance();invalidateTechnologyStandards();invalidatePortfolioOverview();
    el("workspace-error").textContent="Refresh failed. Displayed values may be stale. Use Refresh data to retry. "+e.message;
    el("workspace-error").hidden=false;say(e.message);
  }
}
let pendingCaseRequest=null;
el("case-form").addEventListener("submit",async e=>{
  e.preventDefault();
  if(caseSubmitting)return;
  if(evidenceState!=="ready"||!selectedEvidence()){say("Refresh evidence successfully before creating a case. Your note is preserved.");syncCaseAction();return;}
  caseSubmitting=true;syncCaseAction();
  const submitted={event_id:el("event-select").value,raw_note:el("note").value};
  const payload={event_id:submitted.event_id,note:submitted.raw_note.trim()},serialized=JSON.stringify(payload);
  showSubmittedCase(payload,"pending");say("Recording the captured draft for "+payload.event_id+". Newer form changes will be kept.");
  try{
    if(!pendingCaseRequest||pendingCaseRequest.payload!==serialized)pendingCaseRequest={payload:serialized,key:crypto.randomUUID()};
    await api("/api/cases",payload,{"Idempotency-Key":pendingCaseRequest.key});
    pendingCaseRequest=null;
    const unchanged=caseDraftMatches(submitted);
    if(unchanged)el("note").value="";
    renderNoteCount();showSubmittedCase(payload,"recorded");
    say(unchanged?"Synthetic case recorded. Retry protection avoids duplicate creation for the same request.":"Synthetic case recorded for "+payload.event_id+". Your newer draft has been kept.");
    await refresh();
  }
  catch(e){
    showSubmittedCase(payload,"unconfirmed");
    say(caseDraftMatches(submitted)?e.message+" If the result is uncertain, retry this unchanged form to reuse its request key.":e.message+" The submitted request for "+payload.event_id+" was not confirmed. Your newer draft is preserved. To retry the original request, restore the event and note in Last submitted draft. Submitting the current draft instead starts a separate case request.");
  }finally{caseSubmitting=false;syncCaseAction();}
});
el("draft-form").addEventListener("submit",async e=>{
 e.preventDefault();const b=el("draft-create");b.disabled=true;
 try{await api("/api/cases/"+encodeURIComponent(el("draft-case").value)+"/drafts",{});draftMessage("Versioned synthetic draft created.");await refresh();}
 catch(err){draftMessage(err.message);b.disabled=false;}
});
el("standards-filter").addEventListener("change",renderStandardsCards);
el("standards-export").addEventListener("click",()=>{
  if(!technologyStandardsData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(technologyStandardsData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-hypothetical-technology-standards.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("performance-filter").addEventListener("change",renderPerformanceServices);
el("performance-export").addEventListener("click",()=>{
  if(!servicePerformanceData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(servicePerformanceData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-hypothetical-service-performance.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("value-search").addEventListener("input",renderValueObjectives);
el("value-export").addEventListener("click",()=>{
  if(!businessValueData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(businessValueData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-hypothetical-business-value.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("delivery-search").addEventListener("input",renderDeliveryGates);
el("delivery-export").addEventListener("click",()=>{
  if(!deliveryPlanData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(deliveryPlanData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-hypothetical-delivery-plan.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("assessment-category").addEventListener("change",renderAssessmentRows);
el("assessment-gate").addEventListener("change",renderAssessmentRows);
el("assessment-search").addEventListener("input",renderAssessmentRows);
el("assessment-export").addEventListener("click",()=>{
  if(!assessmentData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(assessmentData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-acceptance-assessment.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("architecture-domain").addEventListener("change",renderArchitectureRows);
el("architecture-status").addEventListener("change",renderArchitectureRows);
el("architecture-search").addEventListener("input",renderArchitectureRows);
el("architecture-export").addEventListener("click",()=>{
  if(!architectureData)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(architectureData,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-architecture-register.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
el("cloud-provider").addEventListener("change",renderCloudRows);
el("cloud-search").addEventListener("input",renderCloudRows);
el("event-select").addEventListener("change",()=>{renderEvidenceContext();renderEvents();});
el("note").addEventListener("input",renderNoteCount);
el("evidence-sort").addEventListener("change",renderEvents);
el("evidence-reset").addEventListener("click",()=>{el("evidence-search").value="";el("category-filter").value="";renderEvents();el("evidence-search").focus();});
el("category-filter").addEventListener("change",renderEvents);
el("evidence-search").addEventListener("input",renderEvents);
el("export").addEventListener("click",()=>{
  if(!currentReport)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(currentReport,null,2)],{type:"application/json"}));
  const a=make("a","");a.href=url;a.download="securecloud-synthetic-report.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);el("report-status").textContent="Synthetic aggregate report prepared.";
});
el("refresh").addEventListener("click",refresh);refresh();

