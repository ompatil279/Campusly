const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const nodes = {};
const ctx = vm.createContext({
  document: {addEventListener(){},querySelector:k=>nodes[k] || {addEventListener(){}}},
  window:{addEventListener(){}},navigator:{onLine:true}, setInterval(){},
  Date: class extends Date {constructor(...a){super(...(a.length?a:["2027-01-29T18:30:00Z"]));}},
});
const run = s => vm.runInContext(s,ctx);
for (const name of ["app","exchange","shell","filters"])
  run(fs.readFileSync(require.resolve("../web/"+name+".js"),"utf8"));
run(`
  const sale = {saved:true, id:11, title:"Book <A>", category:"Art", kind:"Sale",
    state:"Open",expires:"2027-01-30",details:"{}",price:200};
  const brief = {saved:true, id:9, state:"Published", t:{title:"Learn design",
    category:"Art", skills:"Python",deadline:"2027-01-29"}};
  page = "Saved";
  S = {me:{id:1},people:[],campus:{filters:[],settings:{},items:[
    sale,{...sale,id:12,hidden:true},{...sale,id:13,expires:"2027-01-28"},
    {...sale,id:14,saved:false},{...sale,id:15,expires:"2027-02-04"},
    {...sale,id:16,expires:"2027-02-05"}]}, projects:[
    brief,{...brief,id:10,state:"Closed"},{...brief,id:11,saved:false}]};
`);
assert.equal(run("savedEntries().length"),7);
assert.equal(run('savedEntries("PYTHON art").length'),2);
const html=run('savedResults("", "soon")');
assert.match(html,/3 bookmarks/);
assert.ok(html.indexOf("details:9") < html.indexOf("item:11"));
assert.match(html,/Book &#60;A&#62;/);
assert.match(html,/item:15/);
assert.doesNotMatch(html,/item:1[2346]|details:10/);
assert.match(run('savedResults("missing","all")'),/No bookmarks/);
assert.match(run("views.Saved()"), /7 bookmarks/);
assert.match(run('savedResults("", "closed")'), /3 bookmarks/);
assert.match(run('savedResults("python", "open")'), /1 bookmark/);
nodes["#savedHub"]={dataset:{member:"1",scope:"soon"}};
nodes["#savedQuery"]={value:"private"};
assert.match(run("views.Saved()"),/value="private"/);
run('S.me.id=2; S.campus.items=[]; S.projects=[]');
assert.doesNotMatch(run("views.Saved()"),/private/);
console.log("Saved search, availability, agenda ordering, escaping and member reset passed");
