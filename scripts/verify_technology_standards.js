/* Mock DOM verification with local fictional data, not browser acceptance. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const data=JSON.parse(fs.readFileSync(0,"utf8")).technologyStandards;
function node(tag,text,cls){return {tag,textContent:text,className:cls,children:[],value:"",append(...items){this.children.push(...items);},replaceChildren(){this.children=[];}};}
const ids=["standards-summary","standards-cards","standards-filter","standards-count","standards-scope","standards-debt-scope","standards-export"];
const nodes=Object.fromEntries(ids.map(id=>[id,node("div","")]));
const src=fs.readFileSync(path.join(__dirname,"../securecloud/static/app.js"),"utf8");
const start=src.indexOf("let technologyStandardsData=null;"),end=src.indexOf("let servicePerformanceData=null;");
assert.ok(start>=0&&end>start);
const context=vm.createContext({el:id=>nodes[id],make:node});
vm.runInContext(src.slice(start,end),context);
context.renderTechnologyStandards(data);
assert.deepEqual(nodes["standards-summary"].children.map(n=>n.children[1].textContent),["7","3","2","0"]);
assert.equal(nodes["standards-cards"].children.length,7);
assert.equal(nodes["standards-export"].disabled,false);
nodes["standards-filter"].value="modernize";context.renderStandardsCards();
assert.equal(nodes["standards-count"].textContent,"1 of 7 proposals");
assert.match(nodes["standards-cards"].children[0].children.at(-1).textContent,/not approved/);
nodes["standards-filter"].value="evaluate";context.renderStandardsCards();
assert.equal(nodes["standards-count"].textContent,"2 of 7 proposals");
context.invalidateTechnologyStandards();
assert.equal(nodes["standards-export"].disabled,true);
assert.equal(nodes["standards-cards"].children.length,0);
assert.match(nodes["standards-scope"].textContent,/unavailable/);
console.log("Technology standards mock DOM passed: summary, filters, proposed exceptions and stale clearing.");
