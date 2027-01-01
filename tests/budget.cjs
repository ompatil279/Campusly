// Node tests for the real planner handlers, with synthetic saved listings.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const choices = [100, 200, 300, 500].map((cost, id) => ({
  dataset: {cost: String(cost)}, checked: true, disabled: false
}));
const output = {};
const cap = {value: "600", valueAsNumber: 600, validity:{valid:true}};
const people = {valueAsNumber: 3, validity:{valid:true}};
const undo = {hidden:true};
const pin = {setAttribute(key, value) { this[key] = value; }};
const fit = {focus() {}};
const root = {
  querySelector: selector => ({
    "#spendLimit":cap, "#shareCount":people, output,
    '[data-act="undoBudget"]':undo, '[data-act="fitBudget"]':fit,
    "#budgetItem3":choices[3], '[data-act="pinBudget:3"]':pin
  })[selector],
  querySelectorAll: () => choices
};
const ctx = vm.createContext({actions:{}, $: () => root, inr:n => "₹" + n,
  esc:s => String(s).replaceAll("<","&lt;").replaceAll(">","&gt;")});
vm.runInContext(fs.readFileSync(require.resolve("../web/budget.js"),"utf8"),ctx);
const {pinBudget, fitBudget, undoBudget} = ctx.actions;
const state = () => choices.map(x => x.checked);
fitBudget();
assert.deepEqual(state(),[true,true,true,false]);
pinBudget("3");
assert.equal(pin["aria-pressed"], "true");
assert.ok(choices[3].checked && choices[3].disabled && undo.hidden);
fitBudget();
assert.deepEqual(state(),[true,false,false,true]);
assert.match(output.innerHTML,/₹200 each/);
undoBudget();
assert.deepEqual(state(),[true,true,true,true]);
assert.equal(undo.hidden,true);
cap.valueAsNumber = 0;
cap.value = "0";
fitBudget();
assert.deepEqual(state(),[false,false,false,true]);
assert.match(output.innerHTML,/add ₹500/);
pinBudget("3");
fitBudget();
assert.deepEqual(state(),[false,false,false,false]);
people.validity.valid = false;
ctx.updateBudget(root);
assert.match(output.textContent,/whole rupee/);
console.log("Budget priorities, over-limit pins, undo, split and validation passed");
