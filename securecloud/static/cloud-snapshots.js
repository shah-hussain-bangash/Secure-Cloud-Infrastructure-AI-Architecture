/* Transient fictional snapshot comparison. No SDK, provider call or input persistence. */
"use strict";
(() => {
 const el=id=>document.getElementById(id),make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 let catalog=null,example=null,report=null,catalogGeneration=0,comparisonGeneration=0;
 const words=text=>text.replaceAll("_"," ");
 function download(value,name){const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"})),a=make("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 function clearReport(){
  report=null;el("snapshot-export").disabled=true;el("snapshot-provider").disabled=true;
  ["snapshot-summary","snapshot-providers","snapshot-resources"].forEach(id=>el(id).replaceChildren());
  el("snapshot-coverage").textContent="No comparison loaded.";el("snapshot-scope").textContent="Known generated resource IDs and aggregate counts only. No cloud resource deletion is established.";
 }
 function permissions(){["snapshot-submit","snapshot-demo","snapshot-file"].forEach(id=>el(id).disabled=!catalog?.can_compare);}
 function renderResources(){
  el("snapshot-resources").replaceChildren();if(!report)return;
  report.resources.filter(r=>!el("snapshot-provider").value||r.provider===el("snapshot-provider").value).forEach(resource=>{
   const row=make("tr");row.dataset.assessment=resource.assessment;
   [resource.provider,resource.id,words(resource.assessment),resource.changed_fields.join(", ")||"None"].forEach(text=>row.append(make("td",text)));
   el("snapshot-resources").append(row);
  });
 }
 function render(value){
  report=value;const s=value.summary;el("snapshot-summary").replaceChildren();el("snapshot-providers").replaceChildren();
  [["Fresh example batches",s.fresh_example_batches+" / 3"],["Changed generated resources",String(s.changed)],["Absent from complete uploads",String(s.missing_from_complete)],["Unexpected in fresh batches",String(s.unexpected_records_in_compared_batches)]].forEach(([label,text])=>{
   const card=make("article");card.append(make("small",label),make("strong",text));el("snapshot-summary").append(card);
  });
  el("snapshot-coverage").textContent="Catalog resources: "+s.expected_resources+" · Unchanged: "+s.unchanged+" · Not observed in partial uploads: "+s.not_observed_in_partial+" · Not assessed: "+s.not_assessed+".";
  value.providers.forEach(provider=>{
   const row=make("tr");[provider.provider,words(provider.status),provider.completeness||"Not supplied",provider.records_supplied===null?"Not supplied":String(provider.records_supplied),provider.unexpected_records_in_compared_batch===null?"Not assessed":String(provider.unexpected_records_in_compared_batch)].forEach(text=>row.append(make("td",text)));el("snapshot-providers").append(row);
  });
  el("snapshot-provider").disabled=false;el("snapshot-export").disabled=false;
  el("snapshot-scope").textContent=(value.input_origin==="generated_example"?"Generated example. ":"Unverified imported comparison. ")+value.scope;renderResources();
 }
 async function load(){
  const current=++catalogGeneration;++comparisonGeneration;catalog=null;example=null;clearReport();permissions();
  el("snapshot-file").value="";el("snapshot-form").setAttribute("aria-busy","false");el("snapshot-feedback").textContent="";
  ["snapshot-catalog","snapshot-example"].forEach(id=>el(id).disabled=true);el("snapshot-status").textContent="Loading generated planning catalog.";el("snapshot-source").textContent="Loading";
  try{
   const responses=await Promise.all([window.securecloudRequest("/api/cloud-snapshots/catalog"),window.securecloudRequest("/api/cloud-snapshots/example")]);
   if(responses.some(r=>!r.ok))throw Error("Snapshot comparison unavailable. Verify a local session and refresh.");
   const [spec,sample]=await Promise.all(responses.map(r=>r.json()));if(current!==catalogGeneration)return;
   catalog=spec;example=sample;permissions();["snapshot-catalog","snapshot-example"].forEach(id=>el(id).disabled=false);
   el("snapshot-source").textContent=spec.catalog_id;
   el("snapshot-status").textContent=spec.expected_resources.length+" generated resources · fixed scenario clock "+spec.reference_at+". "+(spec.can_compare?"Analyst/admin comparison is available.":"Analyst or admin access is required to compare uploads.");
  }catch(error){if(current===catalogGeneration){el("snapshot-status").textContent=error.message;el("snapshot-source").textContent="Unavailable";}}
 }
 async function compare(input){
  if(!catalog?.can_compare)return;
  const current=++comparisonGeneration,version=catalogGeneration,trigger=document.activeElement,keyboard=["snapshot-demo","snapshot-submit"].includes(trigger.id)&&trigger.matches(":focus-visible");clearReport();el("snapshot-form").setAttribute("aria-busy","true");el("snapshot-submit").disabled=true;el("snapshot-demo").disabled=true;
  el("snapshot-feedback").textContent="Validating uploaded snapshot metadata.";
  try{
   const text=await input;if(current!==comparisonGeneration||version!==catalogGeneration)return;
   if(new TextEncoder().encode(text).length>131072)throw Error("Choose a JSON file no larger than 128 KiB.");
   const response=await window.securecloudRequest("/api/cloud-snapshots/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:text}),value=await response.json();
   if(current!==comparisonGeneration||version!==catalogGeneration)return;
   if(!response.ok)throw Error(typeof value.detail==="string"?value.detail:"Snapshot comparison failed.");
   render(value);if(keyboard&&[trigger,document.body].includes(document.activeElement))el("snapshot-results-heading").focus();el("snapshot-feedback").textContent="Generated planning comparison prepared. Raw uploaded records were not saved; no provider connected and no cloud changes were made.";
  }catch(error){if(current===comparisonGeneration&&version===catalogGeneration)el("snapshot-feedback").textContent=error.message;}
  finally{if(current===comparisonGeneration&&version===catalogGeneration){el("snapshot-file").value="";el("snapshot-form").setAttribute("aria-busy","false");permissions();if(keyboard&&document.activeElement===document.body)trigger.focus();}}
 }
 el("snapshot-form").addEventListener("submit",event=>{
  event.preventDefault();const file=el("snapshot-file").files[0];
  if(!file||file.size>131072){++comparisonGeneration;clearReport();el("snapshot-file").value="";el("snapshot-form").setAttribute("aria-busy","false");permissions();el("snapshot-feedback").textContent="Choose a JSON file no larger than 128 KiB.";return;}
  compare(file.text());
 });
 el("snapshot-demo").addEventListener("click",()=>{if(example)compare(JSON.stringify(example));});
 el("snapshot-catalog").addEventListener("click",()=>{if(catalog){const {can_compare,...data}=catalog;download(data,"securecloud-generated-cloud-catalog.json");}});
 el("snapshot-example").addEventListener("click",()=>{if(example)download(example,"securecloud-generated-cloud-snapshot.json");});
 el("snapshot-export").addEventListener("click",()=>{if(report)download(report,"securecloud-private-cloud-comparison.json");});
 el("snapshot-provider").addEventListener("change",renderResources);
 el("snapshot-clear").addEventListener("click",()=>{++comparisonGeneration;clearReport();el("snapshot-file").value="";el("snapshot-form").setAttribute("aria-busy","false");permissions();el("snapshot-feedback").textContent="Comparison cleared. Pending responses will be ignored.";});
 el("snapshot-refresh").addEventListener("click",load);el("refresh").addEventListener("click",load);load();
})();
