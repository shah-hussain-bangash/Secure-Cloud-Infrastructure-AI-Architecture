/* Generated mock DOM; reads actual navigation markup, not a browser. */
"use strict";
const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const root = path.join(__dirname,"../securecloud/static");
const markup = fs.readFileSync(path.join(root,"index.html"),"utf8");
const navMarkup = markup.match(/<nav id="workspace-navigation"[^>]*>([\s\S]*?)<\/nav>/)[1];
function element(extra={}) {
  return {hidden:false, value:"", textContent:"", disabled:false, listeners:{}, focusCount:0,
    addEventListener(type, callback){this.listeners[type]=callback;},
    focus(){this.focusCount++;}, ...extra};
}
const groups = [...navMarkup.matchAll(/<div class="nav-group">([\s\S]*?)<\/div>/g)].map(group => {
  const links = [...group[1].matchAll(/<a href="(#[^"]+)"([^>]*)>([^<]+)<\/a>/g)].map(([,href,attrs,label])=>{
    const alias = attrs.match(/data-search="([^"]*)"/);
    return element({textContent:label, dataset:{search:alias ? alias[1] : ""}, clicks:0,
      getAttribute(name){assert.equal(name,"href");return href;}, click(){this.clicks++;}});
  });
  return element({querySelectorAll(selector){assert.equal(selector,"a");return links;}});
});
const links=groups.flatMap(g=>g.querySelectorAll("a"));
const nodes={
  "navigation-search-panel":element({hidden:true}),
  "workspace-navigation":element({querySelectorAll(selector){assert.equal(selector,".nav-group");return groups;}}),
  "navigation-search":element(),
  "navigation-search-clear":element({disabled:true}),
  "navigation-search-status":element()
};
const document={getElementById:id=>nodes[id]};
vm.runInNewContext(fs.readFileSync(path.join(root,"navigation-search.js"),"utf8"),{document});
const input=nodes["navigation-search"], clear=nodes["navigation-search-clear"], status=nodes["navigation-search-status"];
const visible=()=>links.filter(l=>!l.hidden).map(l=>l.getAttribute("href"));
function search(query){input.value=query;input.listeners.input();}
function key(name){const e={key:name,prevented:false,stopped:false,preventDefault(){this.prevented=true;},stopPropagation(){this.stopped=true;}};input.listeners.keydown(e);return e;}
assert.equal(links.length,29); assert.equal(visible().length,29); assert.equal(status.textContent,"29 modules");
assert.equal(nodes["navigation-search-panel"].hidden,false); assert.equal(clear.disabled,true);
search("  PHYSICAL security "); assert.deepEqual(visible(),["#service-lifecycle"]); assert.equal(status.textContent,"1 of 29 modules");
assert.equal(groups.filter(g=>!g.hidden).length,1);
search("Azure"); assert.deepEqual(visible(),["#cloud"]);
search("technical-debt"); assert.deepEqual(visible(),["#technology-standards"]); assert.equal(key("Enter").prevented,true); assert.equal(links.find(l=>l.getAttribute("href")==="#technology-standards").clicks,1);
search("architecture"); assert.ok(visible().length>1); assert.equal(key("Enter").prevented,false);
search("unmatchedquery"); assert.equal(visible().length,0); assert.ok(groups.every(g=>g.hidden)); assert.match(status.textContent,/No matching modules/);
search("!!!"); assert.equal(visible().length,0); assert.equal(clear.disabled,false);
clear.listeners.click(); assert.equal(visible().length,29); assert.equal(input.focusCount,1); assert.ok(groups.every(g=>!g.hidden));
search("IAM"); assert.deepEqual(visible(),["#identity"]); const escape=key("Escape"); assert.equal(escape.prevented,true); assert.equal(escape.stopped,true); assert.equal(visible().length,29); assert.equal(key("Escape").stopped,false);
console.log("Navigation search mock checks passed: 29 links, alias/case/token matches, group hiding, no-match, clear, Enter, Escape.");

