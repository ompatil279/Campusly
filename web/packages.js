function serviceEditor() {
  return "<h3>Service packages</h3><p>Basic is required. Add other tiers as needed.</p>" +
    ["Basic","Standard","Premium","Custom"].map(name => {
      const key = name.toLowerCase(), basic = name === "Basic";
      return "<details" + (basic ? " open" : "") + "><summary>" + name + "</summary>" +
        (basic ? "" : input(key, name + " price · INR", "", "number")) +
        input(key+"_scope", "Included deliverables", "", "area", basic) +
        input(key+"_delivery", "Delivery time", "", "text", basic) +
        '<label>Revisions<input type="number" min="0" name="' + key + '_revisions"' +
          (basic ? ' value="0" required' : "") + "></label>" +
        input(key+"_extra", "Optional extra") + input(key+"_fee", "Extra fee · INR", "", "number") +
        "</details>";
    }).join("");
}
function packageTerms(t) {
  return info({Includes: t.scope, Delivery: t.delivery, Revisions: String(t.revisions),
    Extra: t.extra ? t.extra + " · " + inr(t.fee) : ""});
}
function serviceForm(x) {
  const tiers = meta(x).packages;
  return '<form id="bid" data-id="' + x.id + '" data-quote="' + x.price + '">' +
    input("package", "Choose a package", "Basic", Object.keys(tiers)) +
    '<div id="packageTerms"></div><div id="packageExtra"></div>' +
    '<input type="hidden" name="price"><output aria-live="polite"></output>' +
    input("note", "Your requirements", "", "area", true) + submit("Request booking") + "</form>";
}
function bindService(x) {
  const form = sheet.querySelector("#bid");
  if (!form) return;
  const tiers = meta(x).packages;
  const update = () => {
    const name = form.elements.package.value, t = tiers[name];
    const total = (name === "Basic" ? x.price : t.price) + (form.elements.extra?.value === "Yes" ? t.fee : 0);
    form.elements.price.value = total;
    form.querySelector("output").textContent = "Booking total " + inr(total);
  };
  const select = () => {
    const t = tiers[form.elements.package.value];
    $("#packageTerms").innerHTML = packageTerms(t);
    $("#packageExtra").innerHTML = t.extra ? input("extra","Include extra?", "No", ["No","Yes"]) : "";
    update();
  };
  form.addEventListener("change", e => e.target.name === "package" ? select() : update());
  select();
}
function serviceOrder(o, owner) {
  const terms = JSON.parse(o.service_terms);
  return '<section class="stack"><h3>' + esc(terms.name) + " · " + inr(terms.price) + "</h3>" +
    packageTerms(terms) + (o.demo_amount ? tag("Demo checkout recorded · " + inr(o.demo_amount)) :
      !owner && o.stage === "Reserved" ? btn("demoCheckout:" + o.id, "Demo checkout · " + inr(o.price), "credit-card", "primary") : "") +
    "<small>Simulation only. No money moves.</small></section>";
}
actions.demoCheckout = id => {
  if (confirm("Record a simulated checkout for " + inr(orderById(id).price) + "?"))
    return updateOrder("demo_service", id);
};
