/* Read-only workflow projection; exports contain the loaded page only. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n;};
 let filters={kind:"",case_id:"",limit:25},offset=0,report=null,generation=0;
 function clearTable(message){const row=make("tr",""),cell=make("td",message);cell.colSpan=7;row.append(cell);el("audit-rows").replaceChildren(row);}
 async function load(nextOffset=0){
  const current=++generation;report=null;offset=nextOffset;
  ["audit-apply","audit-prev","audit-next","audit-export"].forEach(id=>el(id).disabled=true);
  el("audit-feedback").textContent="";el("audit-status").textContent="Loading recorded workflow actions.";clearTable("Loading audit page.");
  const query=new URLSearchParams({limit:String(filters.limit),offset:String(offset)});
  if(filters.kind)query.set("kind",filters.kind);if(filters.case_id)query.set("case_id",filters.case_id);
  try{
   const response=await window.securecloudRequest("/api/workflow-audit?"+query);
   if(!response.ok)throw Error(response.status===401?"Verify a local access session to inspect workflow records.":response.status===501?"Workflow audit is available for SQLite only.":"Audit page unavailable. Check filters and refresh to retry.");
   const data=await response.json();if(current!==generation)return;
   report=data;el("audit-rows").replaceChildren();
   if(!data.records.length)clearTable("No workflow records on this page. Create a fictional case or change the filters.");
   data.records.forEach(item=>{
    const row=make("tr","");row.append(make("td",item.recorded_at),make("td",item.kind.replaceAll("_"," ")),make("td",item.case_id),make("td",item.revision===null?"Not applicable":String(item.revision)),make("td",[item.current_state,item.decision].filter(Boolean).join(" / ")||"Not recorded"),make("td",item.actor_recorded?"Subject recorded":"Not recorded"),make("td",item.separate_review===null?"Not established":item.separate_review?"Different stored subjects":"Same stored subject"));el("audit-rows").append(row);
   });
   const page=data.pagination;el("audit-status").textContent=page.returned+" records on this page / "+page.total+" matching workflow records. Export includes this page only."+(page.window_exhausted?" Local page window reached; narrow the filters.":"");
   el("audit-prev").disabled=page.offset===0;el("audit-next").disabled=page.next_offset===null;el("audit-export").disabled=false;
  }catch(error){if(current!==generation)return;clearTable("Audit records unavailable.");el("audit-status").textContent=error.message;}
  finally{if(current===generation)el("audit-apply").disabled=false;}
 }
 el("audit-form").addEventListener("submit",event=>{event.preventDefault();filters={kind:el("audit-kind").value,case_id:el("audit-case").value.trim(),limit:Number(el("audit-limit").value)};load(0);});
 el("audit-reset").addEventListener("click",()=>{el("audit-form").reset();filters={kind:"",case_id:"",limit:25};load(0);el("audit-kind").focus();});
 el("audit-prev").addEventListener("click",()=>load(Math.max(0,offset-filters.limit)));
 el("audit-next").addEventListener("click",()=>{if(report&&report.pagination.next_offset!==null)load(report.pagination.next_offset);});
 el("audit-export").addEventListener("click",()=>{
  if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"})),anchor=make("a","");anchor.href=url;anchor.download="securecloud-private-audit-page.json";document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);el("audit-feedback").textContent="Private audit page exported. Case identifiers remain included; this is not a complete or immutable audit log.";
 });
 el("refresh").addEventListener("click",()=>load(offset));load();
})();
