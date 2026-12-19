/* Local implementation status and transient, aggregate-only evaluation analysis. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
 async function load(){
  try{
   const response=await window.securecloudRequest("/api/implementation-status");
   if(!response.ok)throw Error(response.status===401?"Verify a local access session to see implementation status.":"Implementation status unavailable. Refresh to retry.");
   const report=await response.json();el("implementation-cards").replaceChildren();
   report.capabilities.forEach(item=>{
    const card=make("article","","implementation-card"),header=make("div","","panel-head");
    header.append(make("h3",item.title),make("span",item.status,"roadmap-badge"));card.append(header,make("p",item.detail),make("strong","Next step"),make("p",item.next));el("implementation-cards").append(card);
   });
   el("implementation-status").textContent="Runtime: "+report.database+" � Access: "+report.access_mode+" � AI and cloud disconnected";
  }catch(error){el("implementation-status").textContent=error.message;}
 }
 el("refresh").addEventListener("click",load);load();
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
})();

