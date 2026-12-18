/* Mock DOM verification using disposable local reports; not browser acceptance. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const data=JSON.parse(fs.readFileSync(0,"utf8")).servicePerformance;
function node(tag,text,cls){return {tag,textContent:text,className:cls,children:[],value:"",append(...items){this.children.push(...items);},replaceChildren(){this.children=[];}};}
const ids=["performance-summary","performance-services","performance-filter","performance-count","performance-scope","performance-calculation","performance-export"];
const nodes=Object.fromEntries(ids.map(id=>[id,node("div","")]));
const source=fs.readFileSync(path.join(__dirname,"../securecloud/static/app.js"),"utf8");
const start=source.indexOf("let servicePerformanceData=null;"),end=source.indexOf("let businessValueData=null;");
assert.ok(start>=0&&end>start);
const context=vm.createContext({el:id=>nodes[id],make:node});
vm.runInContext(source.slice(start,end),context);
context.renderServicePerformance(data);
assert.deepEqual(nodes["performance-summary"].children.map(n=>n.children[1].textContent),["4","2","1","0"]);
assert.equal(nodes["performance-services"].children.length,4);
assert.equal(nodes["performance-export"].disabled,false);
nodes["performance-filter"].value="unknown";context.renderPerformanceServices();
assert.equal(nodes["performance-services"].children.length,1);
assert.equal(nodes["performance-services"].children[0].children[3].textContent,"Unknown / 98.00%");
nodes["performance-filter"].value="below_example_target";context.renderPerformanceServices();
assert.equal(nodes["performance-count"].textContent,"2 of 4 services");
context.invalidateServicePerformance();
assert.equal(nodes["performance-export"].disabled,true);
for(const id of ["performance-summary","performance-services"])assert.equal(nodes[id].children.length,0);
assert.match(nodes["performance-scope"].textContent,/unavailable/);
console.log("Service performance mock DOM passed: summary, unknown input, filtering and stale clearing.");
