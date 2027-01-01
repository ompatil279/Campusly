const assert = require("node:assert/strict");
const vm = require("node:vm");
const ctx = vm.createContext({actions:{},forms:{}});
vm.runInContext(require("node:fs").readFileSync("web/polls.js","utf8"),ctx);
const p = {slots:[10,20,30,40,50,60], busy:[40], votes:{
  1:["yes","maybe","yes","yes","yes","yes"],
  2:["yes","maybe","no","yes","maybe","maybe"]
}};
const times = Array.from(ctx.rankedTimes(p,15));
const valid = times.filter(t=>!t.reason);
assert.deepEqual(valid.map(t=>t.start), [50,60,30,20]);
assert.equal(valid[0].index,4);
assert.equal(valid[0].yes,1);
assert.equal(valid[0].maybe,1);
assert.equal(times.find(t=>t.start===10).reason,"Past");
assert.equal(times.find(t=>t.start===40).reason,"Calendar conflict");
assert.deepEqual(p.slots,[10,20,30,40,50,60]);
