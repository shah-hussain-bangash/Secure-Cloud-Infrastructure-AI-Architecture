/* Mock DOM checks with disposable local report data; not browser acceptance. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const data=JSON.parse(fs.readFileSync(0,"utf8")).businessValue;
function node(tag,text,cls){return {tag,textContent:text,className:cls,children:[],value:"",append(...items){this.children.push(...items);},replaceChildren(){this.children=[];}};}
const ids=["value-summary","value-objectives","value-search","value-count","value-scope","value-calculation","value-scenarios","value-export"];
const nodes=Object.fromEntries(ids.map(id=>[id,node("div","")]));
const source=fs.readFileSync(path.join(__dirname,"../securecloud/static/app.js"),"utf8");
const start=source.indexOf("let businessValueData=null;"),end=source.indexOf("let deliveryPlanData=null;");
assert.ok(start>=0&&end>start);
const context=vm.createContext({el:id=>nodes[id],make:node,fillRows:(id,rows,keys)=>{nodes[id].children=rows.map(r=>keys.map(k=>r[k]));}});
vm.runInContext(source.slice(start,end),context);
context.renderBusinessValue(data);
assert.deepEqual(nodes["value-summary"].children.map(n=>n.children[1].textContent),["5","3","0","Not approved"]);
assert.equal(nodes["value-objectives"].children.length,5);
assert.equal(nodes["value-export"].disabled,false);
assert.deepEqual(nodes["value-scenarios"].children.map(r=>r.slice(-1)[0]),["-33.96%","19.23%","-9.09%"]);
nodes["value-search"].value="IAM-02";context.renderValueObjectives();
assert.equal(nodes["value-objectives"].children.length,1);
nodes["value-search"].value="nonexistent";context.renderValueObjectives();
assert.equal(nodes["value-count"].textContent,"0 of 5 objectives");
context.invalidateBusinessValue();
assert.equal(nodes["value-export"].disabled,true);
for(const id of ["value-summary","value-objectives","value-scenarios"])assert.equal(nodes[id].children.length,0);
assert.match(nodes["value-scope"].textContent,/unavailable/);
console.log("Business value mock DOM checks passed: metrics, scenarios, search, empty state, stale clearing.");
