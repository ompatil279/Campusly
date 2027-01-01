const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const ctx = vm.createContext({
  document: {addEventListener(){}, querySelector(){return {addEventListener(){}};}},
  window:{addEventListener(){}}, setInterval(){}
});
for(const name of ["app","pickups"])
  vm.runInContext(fs.readFileSync(require.resolve("../web/"+name+".js"),"utf8"), ctx);
const meetings = [
  ["2027-01-31T23:50","Agreed"],["2027-02-01T00:05","Proposed"],
  ["2027-02-01T00:05","Agreed"],["2027-02-01T01:05","Proposed"]
].map(([meeting,status],i)=>({id:i+1,meeting,status,version:2,needs_reply:i===1,
  title:"Book <"+i+">",place:i===0?"East Gate":"Library"}));
const gaps = ctx.pickupGaps([...meetings].reverse());
assert.deepEqual(meetings.map(m=>gaps.get(m.id)),[15,0,0,60]);
assert.equal(ctx.pickupGaps([meetings[0]]).size,0);
assert.match(ctx.pickupTimeline([]),/No pickups/);
const html = ctx.pickupTimeline(meetings);
assert.equal(html.match(/data-pickup-date=/g).length,2);
assert.equal(html.match(/data-act="pickupCalendar:/g).length,2);
assert.match(html,/pickupCalendar:1:2/);
assert.match(html,/Review proposal/);
assert.match(html,/Book &#60;0&#62;/);
assert.match(html,/Same time as another pickup/);
assert.match(html,/>23:50</);
const cards = meetings.map(m=>{
  const nodes = {strong:{textContent:m.title},".pickup-place":{textContent:m.place},".pickup-gap":{}};
  return {dataset:{gap:String(gaps.get(m.id)),day:m.meeting.slice(0,10),
    status:m.needs_reply?"reply":m.status==="Agreed"?"confirmed":"waiting"},querySelector:k=>nodes[k]};
});
const headings = ["2027-01-31","2027-02-01"].map(pickupDate=>({dataset:{pickupDate}}));
const fields = {"#pickupCount":{}};
function select(value,buffer="30",query=""){
  Object.assign(fields,{"#pickupState":{value},"#pickupBuffer":{value:buffer},"#pickupQuery":{value:query}});
  ctx.updatePickupAgenda({querySelector:k=>fields[k],querySelectorAll:k=>k===".pickup-entry"?cards:headings});
  return cards.map(c=>!c.hidden);
}
assert.deepEqual(select("close"),[true,true,true,false]);
assert.deepEqual(select("close","15"),[false,true,true,false]);
assert.equal(headings[0].hidden,true);
assert.deepEqual(select("confirmed","60","GATE book"),[true,false,false,false]);
assert.equal(cards[0].querySelector(".pickup-gap").hidden,false);
assert.deepEqual(select("reply"),[false,true,false,false]);
assert.deepEqual(select("waiting"),[false,false,false,true]);
select("all","30","absent");
assert.match(fields["#pickupCount"].textContent,/No matching/);
assert.ok(headings.every(h=>h.hidden));
console.log("Pickup schedule, cross-midnight buffers, filtering and calendar versions passed");
