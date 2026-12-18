/* Node-only mocked DOM interaction check; no browser, no network, no real credentials. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ids = ["demo-user","demo-password","signin-feedback","toggle-password","fill-demo","demo-signin"];
function node(){return {value:"",type:"password",textContent:"",events:{},attributes:{},focused:false,addEventListener(k,fn){this.events[k]=fn;},focus(){this.focused=true;},setAttribute(k,v){this.attributes[k]=v;}};}
const nodes = Object.fromEntries(ids.map(id=>[id,node()]));
const submit = node();
nodes["demo-signin"].querySelector = () => submit;
let destination = null, prevented = false;
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../securecloud/static/signin.js"),"utf8"), {
  document:{getElementById:id=>nodes[id]},
  window:{location:{assign:path=>{destination=path;}}}
});
const event = {preventDefault(){prevented=true;}};
nodes["demo-user"].value = "incorrect-demo";
nodes["demo-password"].value = "incorrect-demo";
nodes["demo-signin"].events.submit(event);
assert.equal(prevented,true);
assert.equal(destination,null);
assert.equal(nodes["demo-password"].value,"");
assert.equal(nodes["demo-password"].focused,true);
assert.match(nodes["signin-feedback"].textContent,/fictional demo credentials/);
nodes["fill-demo"].events.click();
assert.equal(submit.focused,true);
assert.equal(nodes["demo-user"].value,"demo.architect");
nodes["toggle-password"].events.click();
assert.equal(nodes["demo-password"].type,"text");
assert.equal(nodes["toggle-password"].attributes["aria-pressed"],"true");
nodes["toggle-password"].events.click();
assert.equal(nodes["demo-password"].type,"password");
assert.equal(nodes["toggle-password"].attributes["aria-pressed"],"false");
nodes["demo-signin"].events.submit(event);
assert.equal(destination,"/");
assert.equal(nodes["demo-password"].value,"");
console.log("Mock DOM checks passed: rejection, field clearing, autofill, toggle and local navigation. Not browser verification.");
