/* Local implementation status and transient, aggregate-only evaluation analysis. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
 let recordedRows=null,implementationRead=0;
 const statusNames={implemented:"Implemented",simulated:"Simulated",blocked:"Blocked",pending:"Pending acceptance"};
 function renderRecordedRows(){
  const query=el("capability-search").value.trim().toLowerCase(),state=el("capability-filter").value;
  const rows=(recordedRows||[]).filter(row=>(!state||row.status===state)&&(!query||[row.title,row.verified_scope,row.limitation,row.next_step].join(" ").toLowerCase().includes(query)));
  const target=el("capability-rows");target.replaceChildren();
  rows.forEach(row=>{
   const tr=make("tr");tr.dataset.capabilityId=row.id;
   const title=make("th",row.title);title.scope="row";
   const stateCell=make("td"),badge=make("span",statusNames[row.status],"capability-badge");badge.dataset.state=row.status;stateCell.append(badge);
   const scope=make("td");scope.append(make("strong",row.verified_scope),make("p",row.limitation));
   const sources=make("td");
   row.evidence.forEach(source=>{
    const link=make("a",source.label+(source.revision?" · "+source.revision.slice(0,7):""));link.href=source.url;link.target="_blank";link.rel="noopener noreferrer";
    sources.append(link,make("small","Recorded result: "+source.result+(source.revision?" | Reviewed source: "+source.revision:"")));
   });
   tr.append(title,stateCell,scope,sources,make("td",row.next_step));target.append(tr);
  });
  if(!rows.length){const tr=make("tr"),cell=make("td",recordedRows?"No matching capabilities. Change or clear filters.":"No accepted evidence record is displayed. Refresh recorded status to retry.");cell.colSpan=5;tr.append(cell);target.append(tr);}
  el("capability-count").textContent=recordedRows?rows.length+" of "+recordedRows.length+" recorded capabilities":"Evidence register unavailable or loading.";
  el("capability-reset").disabled=!recordedRows||(!query&&!state);
 }
 function renderRecordedEvidence(report){
  recordedRows=report?.available?report.capabilities:null;
  const root=el("capability-evidence");root.dataset.state=recordedRows?"ready":"unavailable";root.setAttribute("aria-busy","false");
  el("capability-search").disabled=!recordedRows;el("capability-filter").disabled=!recordedRows;
  el("capability-record").textContent=recordedRows?"Recorded "+report.recorded_on+" · Author-maintained snapshot · Record "+report.registry_sha256.slice(0,12):"Recorded evidence is unavailable. No capability, cloud or release acceptance is inferred.";
  renderRecordedRows();
 }
 el("capability-search").addEventListener("input",renderRecordedRows);
 el("capability-filter").addEventListener("change",renderRecordedRows);
 el("capability-reset").addEventListener("click",()=>{el("capability-search").value="";el("capability-filter").value="";renderRecordedRows();el("capability-search").focus();});
 el("capability-refresh").addEventListener("click",load);
 let currentEnvironment=null;
 function renderEnvironment(report){
  currentEnvironment=report&&report.available?report:null;el("environment-export").disabled=!currentEnvironment;
  el("environment-versions").replaceChildren();
  if(!currentEnvironment){
   const row=make("tr"),cell=make("td","Version comparison unavailable.");cell.colSpan=4;row.append(cell);el("environment-versions").append(row);
   el("environment-status").textContent=report?.note||"Version comparison unavailable. Refresh to retry.";return;
  }
  const rows=[{name:"Python",expected:report.python.expected_minor+".x",actual:report.python.actual,matches:report.python.matches},...report.packages];
  rows.forEach(item=>{const row=make("tr"),comparison=make("td",item.matches?"Matches":"Different or missing");comparison.dataset.matches=String(item.matches);row.append(make("th",item.name),make("td",item.expected),make("td",item.actual||"Not installed"),comparison);row.firstChild.scope="row";el("environment-versions").append(row);});
  el("environment-status").textContent=report.reference_environment_matches?"Listed versions match the reference. No tests were run by this comparison.":"Reference environment differs. Strict local validation will stop before testing.";
  if(report.unsupported_requirement_count)el("environment-status").textContent+=" Unsupported requirement lines: "+report.unsupported_requirement_count+".";
 }
 el("environment-export").addEventListener("click",()=>{
  if(!currentEnvironment)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(currentEnvironment,null,2)],{type:"application/json"})),a=make("a");a.href=url;a.download="securecloud-environment-comparison.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  el("environment-feedback").textContent="Version comparison exported. This is not a test result or release approval.";
 });
 async function load(){
  const readId=++implementationRead;
  el("implementation-cards").replaceChildren();
  renderRecordedEvidence(null);el("capability-evidence").dataset.state="loading";el("capability-evidence").setAttribute("aria-busy","true");el("capability-record").textContent="Loading the recorded evidence snapshot; no tests or provider queries are run.";el("capability-refresh").disabled=true;
  currentEnvironment=null;el("environment-export").disabled=true;el("environment-feedback").textContent="";el("environment-status").textContent="Checking installed versions.";
  try{
   const response=await window.securecloudRequest("/api/implementation-status");
   if(!response.ok)throw Error(response.status===401?"Verify a local access session to see implementation status.":"Implementation status unavailable. Refresh to retry.");
   const report=await response.json();if(readId!==implementationRead)return;renderRecordedEvidence(report.recorded_evidence);el("implementation-cards").replaceChildren();
   renderEnvironment(report.environment);
   report.capabilities.forEach(item=>{
    const card=make("article","","implementation-card"),header=make("div","","panel-head");
    header.append(make("h3",item.title),make("span",item.status,"roadmap-badge"));card.append(header,make("p",item.detail),make("strong","Next step"),make("p",item.next));el("implementation-cards").append(card);
   });
   el("implementation-status").textContent="Runtime: "+report.database+" · Access: "+report.access_mode+" · AI and cloud disconnected";
  }catch(error){if(readId!==implementationRead)return;el("implementation-status").textContent=error.message;renderEnvironment(null);renderRecordedEvidence(null);}
  finally{if(readId===implementationRead)el("capability-refresh").disabled=false;}
 }
 el("refresh").addEventListener("click",load);el("environment-refresh").addEventListener("click",load);load();
 let currentReport=null;
 el("observation-form").addEventListener("submit",async event=>{
  event.preventDefault();const button=event.currentTarget.querySelector("button");button.disabled=true;
  currentReport=null;el("observation-export").disabled=true;el("observation-result").textContent="";
  const file=el("observation-file").files[0];
  try{
   if(!file||file.size>65536)throw Error("Choose a CSV file no larger than 64 KiB.");
   const response=await window.securecloudRequest("/api/evaluation-analysis",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv_text:await file.text(),planned_participants:Number(el("observation-plan").value)})});
   const data=await response.json();
   if(!response.ok)throw Error(typeof data.detail==="string"?data.detail:"Analysis could not be completed. Verify the CSV format and access role.");
   currentReport=data;el("observation-result").textContent=JSON.stringify(data,null,2);el("observation-export").disabled=false;
   el("observation-feedback").textContent="Private aggregate prepared. Rows were processed transiently and were not saved.";
  }catch(error){el("observation-feedback").textContent=error.message;}
  finally{el("observation-file").value="";button.disabled=false;}
 });
 el("observation-export").addEventListener("click",()=>{
  if(!currentReport)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(currentReport,null,2)],{type:"application/json"}));
  const a=make("a");a.href=url;a.download="securecloud-private-evaluation-aggregate.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 });
 el("observation-clear").addEventListener("click",()=>{currentReport=null;el("observation-result").textContent="";el("observation-feedback").textContent="Analysis cleared from this page.";el("observation-file").value="";el("observation-export").disabled=true;});

 let recoveryReport=null;
 function renderRecovery(report){
  recoveryReport=report;el("recovery-export").disabled=!report;
  el("recovery-summary").replaceChildren();el("recovery-checks").replaceChildren();el("recovery-tables").replaceChildren();
  if(!report){const row=make("tr"),cell=make("td","No rehearsal run in this server session.");cell.colSpan=3;row.append(cell);el("recovery-tables").append(row);return;}
  [["Checks passed",Object.values(report.checks).filter(Boolean).length+" / "+Object.keys(report.checks).length],["Tables compared",String(report.table_count)],["Rows compared",String(report.tables.reduce((total,row)=>total+row.rows,0))],["Active workspace","Unmodified by rehearsal"]].forEach(([label,value])=>{const card=make("article");card.append(make("small",label),make("strong",value));el("recovery-summary").append(card);});
  Object.entries(report.checks).forEach(([name,passed])=>{const item=make("p",(passed?"Pass · ":"Failed · ")+name.replaceAll("_"," "));item.dataset.passed=String(passed);el("recovery-checks").append(item);});
  report.tables.forEach(row=>{const tr=make("tr");tr.append(make("td",row.table),make("td",String(row.rows)),make("td",row.matched?"Matched":"Different"));el("recovery-tables").append(tr);});
 }
 async function recoveryStatus(){
  try{
   const response=await window.securecloudRequest("/api/recovery/status");
   if(!response.ok)throw Error("Verify a local access session to inspect recovery status.");
   const data=await response.json();el("recovery-run").disabled=!data.available||!data.can_rehearse;
   renderRecovery(data.last_rehearsal);
   el("recovery-status").textContent=!data.available?"Recovery rehearsal is available for SQLite only.":!data.can_rehearse?"An admin role is required to run a rehearsal in bearer mode.":data.last_rehearsal?(data.last_rehearsal.passed?"Last local rehearsal passed · ":"Last local rehearsal failed · ")+data.last_rehearsal.recorded_at:"Ready for a disposable local rehearsal. No run recorded yet.";
  }catch(error){el("recovery-status").textContent=error.message;el("recovery-run").disabled=true;}
 }
 el("refresh").addEventListener("click",recoveryStatus);recoveryStatus();
 el("recovery-run").addEventListener("click",async()=>{
  el("recovery-run").disabled=true;el("recovery-status").textContent="Comparing disposable snapshot and restored copies…";
  try{
   const response=await window.securecloudRequest("/api/recovery/rehearse",{method:"POST"});const report=await response.json();
   if(!response.ok)throw Error(typeof report.detail==="string"?report.detail:"Local recovery rehearsal failed.");
   renderRecovery(report);el("recovery-status").textContent=report.passed?"Local snapshot/restore checks passed. Active workspace unmodified by rehearsal.":"One or more recovery checks failed. Inspect the recorded comparison.";
  }catch(error){el("recovery-status").textContent=error.message;}
  finally{el("recovery-run").disabled=false;}
 });
 el("recovery-export").addEventListener("click",()=>{
  if(!recoveryReport)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(recoveryReport,null,2)],{type:"application/json"}));const a=make("a");a.href=url;a.download="securecloud-local-recovery-result.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 });

 let packageContentId=null,packageAllowed=false;
 async function packageStatus(){
  try{
   const response=await window.securecloudRequest("/api/review-package/status");
   if(!response.ok)throw Error("Verify a local access session to inspect review package status.");
   const data=await response.json();packageContentId=data.available?data.content_id:null;packageAllowed=!!(data.available&&data.can_download);
   el("review-package-download").disabled=!packageAllowed;el("review-package-id").textContent=packageContentId||"Not prepared";
   el("review-package-status").textContent=!data.available?(data.note||"Selected review files are unavailable."):!data.can_download?"A reviewer or admin role is required to download this package.":data.selected_files+" selected files · "+Math.ceil(data.source_bytes/1024)+" KiB before compression · Independent review not assessed";
  }catch(error){packageContentId=null;packageAllowed=false;el("review-package-download").disabled=true;el("review-package-status").textContent=error.message;}
 }
 el("refresh").addEventListener("click",packageStatus);packageStatus();
 el("review-package-download").addEventListener("click",async()=>{
  if(!packageContentId)return;
  el("review-package-download").disabled=true;el("review-package-feedback").textContent="Preparing the selected snapshot…";
  try{
   const response=await window.securecloudRequest("/api/review-package",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_content_id:packageContentId})});
   if(!response.ok){const error=await response.json();if(response.status===409)await packageStatus();throw Error(typeof error.detail==="string"?error.detail:"Review package could not be prepared.");}
   const contentId=response.headers.get("X-Review-Content-ID"),blob=await response.blob();
   const url=URL.createObjectURL(blob),a=make("a");a.href=url;a.download="securecloud-review-"+(contentId||packageContentId).slice(0,12)+".zip";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
   el("review-package-feedback").textContent="Review package prepared · Source "+(contentId||packageContentId).slice(0,12)+" · Independent review remains unassessed.";
  }catch(error){el("review-package-feedback").textContent=error.message;}
  finally{el("review-package-download").disabled=!packageAllowed;}
 });
})();
