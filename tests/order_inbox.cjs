// Run the real Orders view with synthetic member data and a small DOM stub.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const nodes = {};
const ctx = vm.createContext({
  document: {
    querySelector: key => nodes[key] || (key === "#orderTools" ? null : {addEventListener() {}, focus() {}}),
    addEventListener() {},
  },
  window: {addEventListener() {}},
  setInterval() {}, lucide: {createIcons() {}}, appearance: {apply() {}},
});
const run = code => vm.runInContext(code, ctx);
for (const name of ["app", "exchange"]) {
  run(fs.readFileSync(require.resolve("../web/" + name + ".js"), "utf8"));
}
run(`
  const deal = (id, owner, stage, unread, kind="Sale") => ({
    id, owner, u: owner === 1 ? 2 : 1, stage, unread, kind, title: "Book " + id,
    pickup: id === 4 ? {place:"East Gate"} : null
  });
  S = {me:{id:1}, people:[{id:2,name:"Asha"}], campus:{deals:[
    deal(6,1,"Offered",1), deal(5,2,"Offered",3), deal(4,2,"Booked",3),
    deal(3,1,"Booked",0,"Service"), deal(2,1,"Declined",0), deal(1,2,"Completed",0)
  ]}};
`);
const ids = (stage, side, sort, query="", limit=20) => {
  ctx.args = [query, stage, limit, side, sort];
  return [...run("orderResults(...args)").matchAll(/data-act="order:(\d+)"/g)].map(m => +m[1]);
};
assert.deepEqual(ids("Review offers"), [6]);
assert.deepEqual(ids("Offers","My requests"), [5]);
assert.deepEqual(ids("Pickups", "My requests", "Newest first","GATE asha"), [4]);
assert.deepEqual(ids("All orders","My listings","Oldest first"), [2,3,6]);
assert.deepEqual(ids("Unread", undefined, "Most unread","",2), [5,4]);
assert.deepEqual(ids("All orders"), [6,5,4,3,2,1]);
assert.deepEqual(ids("Cancelled"), [2]);
assert.match(run("views.Orders()"), /Order role/);
console.log("Order role, search, pickup, sort and pagination checks passed");

const panel = run("views.Orders()");
assert.match(panel, /Offers to review<\/span><strong>1</);
assert.match(panel, /Unread threads<\/span><strong>3</);
assert.match(panel, /Pickup orders<\/span><strong>1</);
nodes["#orderTools"] = {dataset:{member:"1",limit:"40"}};
nodes["#orderQuery"] = {value:"Private search"};
nodes["#orderStage"] = {value:"Offers"};
nodes["#orderSort"] = {value:"Oldest first"};
nodes["#orderSide"] = {value:"My requests"};
nodes["#orderResults"] = {};
for (const stage of ["Review offers","Unread","Pickups"]) {
  nodes['[data-act="orderShortcut:' + stage + '"]'] = {
    setAttribute(key, value) { this[key] = value; }
  };
}
assert.match(run("views.Orders()"), /Private search/);
run("S.me.id = 2");
assert.doesNotMatch(run("views.Orders()"), /Private search|data-limit="40"|<option selected>My requests/);
run("S.me.id = 1; actions.orderShortcut('Unread')");
assert.equal(nodes["#orderQuery"].value, "");
assert.equal(nodes["#orderSide"].value, "All activity");
assert.equal(nodes["#orderSort"].value, "Most unread");
assert.equal(nodes["#orderTools"].dataset.limit, 20);
assert.equal(nodes['[data-act="orderShortcut:Unread"]']["aria-pressed"], "true");
assert.match(nodes["#orderResults"].innerHTML, /3 of 3 orders/);
run("actions.orderShortcut('Unread')");
assert.equal(nodes["#orderStage"].value, "All orders");
assert.match(nodes["#orderResults"].innerHTML, /6 of 6 orders/);
console.log("Order shortcut counts, toggles and member isolation passed");
