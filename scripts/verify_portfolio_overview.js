/* Mock DOM overview check. Input: disposable local snapshot JSON; not browser verification. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const data=JSON.parse(fs.readFileSync(0,"utf8"));
function node(tag,text,cls){return {tag,textContent:text,className:cls,children:[],append(...items){this.children.push(...items);},replaceChildren(){this.children=[];}};}
const nodes={"portfolio-metrics":node("div",""),"portfolio-status":node("p","")};
const source=fs.readFileSync(path.join(__dirname,"../securecloud/static/app.js"),"utf8");
const start=source.indexOf("function renderPortfolioOverview("),end=source.indexOf("function renderFinops(data)");
assert.ok(start>=0&&end>start);
const context=vm.createContext({el:id=>nodes[id],make:node});
vm.runInContext(source.slice(start,end),context);
context.renderPortfolioOverview(data);
const cards=nodes["portfolio-metrics"].children;
assert.equal(cards.length,8);
assert.deepEqual(cards.map(c=>c.children[1].textContent),["11","27","8","4","6","5","16/16","4"]);
assert.deepEqual(cards.map(c=>c.href),["#architecture-map","#architecture","#grc","#itsm","#finops","#data-governance","#ai-governance","#continuity"]);
assert.match(nodes["portfolio-status"].textContent,/not been approved/);
context.renderPortfolioOverview(data);
assert.equal(nodes["portfolio-metrics"].children.length,8);
context.invalidatePortfolioOverview();
assert.equal(nodes["portfolio-metrics"].children.length,0);
assert.match(nodes["portfolio-status"].textContent,/unavailable/);
console.log("Portfolio overview mock DOM checks passed: 8 source-derived cards, links, repeat render, stale clearing.");
