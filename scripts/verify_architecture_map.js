/* Mock DOM interaction check, not actual browser rendering. Supply conceptual_map JSON via stdin. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const data=JSON.parse(fs.readFileSync(0,"utf8"));
function node(tag,text,cls){
  return {tag,textContent:text,className:cls,children:[],dataset:{},attrs:{},events:{},
    append(...items){this.children.push(...items);},replaceChildren(){this.children=[];},
    setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,fn){this.events[k]=fn;},
    querySelectorAll(){return this.children.flatMap(function walk(n){return [n,...n.children.flatMap(walk)];}).filter(n=>n.tag==="button"&&n.dataset.domain);}
  };
}
const ids=["map-summary","map-scope","map-groups","map-detail-title","map-detail-status","map-detail-rows","map-related-link"];
const nodes=Object.fromEntries(ids.map(id=>[id,node("div","")]));
const source=fs.readFileSync(path.join(__dirname,"../securecloud/static/app.js"),"utf8");
const start=source.indexOf('let mapSelected="Cloud";');
const end=source.indexOf("function renderGrc(data)");
assert.ok(start>=0&&end>start);
const context=vm.createContext({el:id=>nodes[id],make:node,fillRows:(id,rows)=>{nodes[id].children=rows;}});
vm.runInContext(source.slice(start,end),context);
context.renderArchitectureMap(data);
const cards=()=>nodes["map-groups"].querySelectorAll();
assert.equal(cards().length,11);
assert.equal(nodes["map-detail-title"].textContent,"Multi-cloud planning");
assert.equal(nodes["map-detail-rows"].children.length,3);
assert.equal(cards().filter(b=>b.attrs["aria-pressed"]==="true").length,1);
const ai=cards().find(b=>b.dataset.domain==="AI");
ai.events.click();
assert.equal(ai.attrs["aria-pressed"],"true");
assert.equal(cards().filter(b=>b.attrs["aria-pressed"]==="true").length,1);
assert.equal(nodes["map-detail-title"].textContent,"AI governance");
assert.equal(nodes["map-related-link"].href,"#ai-governance");
assert.equal(nodes["map-detail-rows"].children.length,3);
context.renderArchitectureMap(data);
assert.equal(nodes["map-detail-title"].textContent,"AI governance");
assert.equal(cards().filter(b=>b.attrs["aria-pressed"]==="true").length,1);
context.invalidateArchitectureMap();
assert.equal(cards().length,0);
assert.equal(nodes["map-detail-rows"].children.length,0);
assert.match(nodes["map-scope"].textContent,/unavailable/);
console.log("Architecture map mock DOM checks passed: card count, selection, detail, refresh preservation and stale clearing. Not browser verification.");
