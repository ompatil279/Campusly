// Exercise the actual eligibility and ranking functions with synthetic listings.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const ctx = vm.createContext({
  document: {addEventListener() {}, querySelector() { return {addEventListener() {}}; }}, window: {addEventListener() {}},
  setInterval() {}, onCampus: id => id !== 3,
});
const run = code => vm.runInContext(code, ctx);
for (const name of ["app", "exchange", "prices"])
  run(fs.readFileSync(require.resolve("../web/" + name + ".js"), "utf8"));
run(`
  const source = {id:1, owner:2, state:"Open", kind:"Sale", category:"Books",
    expires:"2099-01-01", price:500, details:'{"condition":"Good"}'};
  const invalid = [{auction:true}, {hidden:true}, {state:"Closed"}, {owner:1},
    {owner:3}, {kind:"Wanted"}, {kind:"Rental"}, {category:"Other"}, {price:500},
    {price:0}, {expires:"2000-01-01"}];
  S = {me:{id:1}, campus:{items:[source, ...invalid.map((fields,i) =>
    ({...source, price:1, id:10+i, ...fields}))]}};
`);
assert.equal(run("lowerPrices(source).length"), 0);
run(`
  items().push({...source,id:2,price:200,details:'{"condition":"Fair"}'},
    {...source,id:3,price:400}, {...source,id:4,price:300}, {...source,id:5,price:450});
`);
assert.equal(run("lowerPrices(source).map(y => y.id).join()"), "4,3,5");
assert.equal(run("lowerPrices({...source, owner:1}).length"), 0);
assert.throws(() => run("actions.previewPair(1,10)"), /no longer available/);
assert.equal(run("saleStats([{price:1}]).bands.at(-1).count"), 1);
assert.equal(run("saleStats([{price:2},{price:3}]).median"), 2.5);
console.log("Price eligibility, ranking, preview validation and bands passed");

const groups = run("listingBenchmarks(source)");
assert.equal(groups.length, 2);
assert.equal(groups[0].count, 4);
assert.equal(groups[0].median, 425);
assert.equal(groups[1].median, 400);
assert.equal(groups[1].cheaper, 4);
assert.match(run("listingPricePanel(source)"), /₹75 above the median/);
assert.equal(run("listingPricePanel({...source, owner:3})"), "");
assert.equal(run("listingPricePanel({...source, auction:true})"), "");
assert.equal(run("listingPricePanel({...source, category:'Other'})"), "");
assert.doesNotMatch(run("priceGauge(500,{low:500,high:500,median:500,cheaper:0,count:4})"), /NaN|Infinity/);
assert.equal(run("priceDistance(300,300)"), "At the median");
console.log("Price snapshot eligibility, sample sizes, medians and flat ranges passed");

assert.match(run("listingPricePanel(source)"), /Try an offer/);
assert.equal(run("offerPreview({...source,owner:1}, {})"), "");
assert.equal(run("offerEstimate(500,400,350)"), "₹150 less (30.0%) · ₹50 below the median");
for (const amount of [0, 501, -1, 3.5, NaN]) {
  ctx.amount = amount;
  assert.match(run("offerEstimate(500,400,amount)"), /whole rupee/);
}
run(`
  const result = {};
  const field = {max:"500",value:500,get valueAsNumber(){return Number(this.value)},
    closest:()=>({dataset:{median:"400"},querySelector:()=>result})};
  document.querySelector = () => field;
  actions.previewDiscount("10");
`);
assert.equal(run("field.valueAsNumber"), 450);
assert.match(run("result.textContent"), /₹50 less/);
run('actions.previewDiscount("75")');
assert.equal(run("field.valueAsNumber"), 450);
assert.equal(run("source.price"), 500);
console.log("Offer preview calculations, limits and original price preservation passed");
