/* Memory-only bearer session. No cookies, URL tokens, persistent storage or external requests. */
"use strict";
(() => {
  let token="";
  const el=id=>document.getElementById(id);
  window.securecloudRequest=(path,options={})=>{
    if(!path.startsWith("/api/"))throw Error("Only same-origin API requests are supported");
    return fetch(path,{...options,cache:"no-store",headers:{...options.headers,...(token?{Authorization:"Bearer "+token}:{})}});
  };
  const refresh=()=>el("refresh").click();
  el("access-session-form").addEventListener("submit",async event=>{
    event.preventDefault();const button=event.currentTarget.querySelector("button");button.disabled=true;
    token=el("access-token").value.trim();el("access-token").value="";
    try{
      const response=await window.securecloudRequest("/api/auth/me");
      if(!response.ok)throw Error("Token not accepted. Check local issuer, audience, validity and role configuration.");
      const session=await response.json();
      if(!session.authenticated)throw Error("This server is in fixture mode. Configure bearer mode before testing authenticated roles.");
      el("access-session-feedback").textContent="Local session verified · Roles: "+session.roles.join(", ");
      el("access-end").disabled=false;refresh();
    }catch(error){token="";el("access-session-feedback").textContent=error.message;}
    finally{button.disabled=false;}
  });
  el("access-end").addEventListener("click",()=>{token="";window.location.reload();});
  fetch("/api/auth/config",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(config=>{
    el("access-mode").textContent=config.mode==="bearer"?"Bearer access enabled · A local test token is required":"Fixture mode · No authentication enforced";
    if(config.workspace_binding_enforced)el("access-mode").textContent+=" / Workspace token and database binding enforced";
    el("access-session-form").hidden=config.mode!=="bearer";
    const banner=el("runtime-scope");
    if(config.mode==="bearer")banner.textContent="Local bearer authentication and roles are enforced. Generated data only; no identity-provider sign-in, live cloud, model inference or operational authority.";
  }).catch(()=>{el("access-mode").textContent="Access configuration unavailable. Retry when the local API is running.";});
})();
