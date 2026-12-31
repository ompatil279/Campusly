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
  setInterval() {},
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
