// Only product discovery uses these filters. Personal shelves stay independent.
let productFilters = {}, productPage = {ids: [], next: null}, cursors = [];
actions.advanced = () => {
  const f = page === "Products" ? productFilters : {};
  const kinds = ["", "Sale", "Rental", "Exchange", "Wanted", "Group buy"];
  modal("Product filters", '<form id="products">' +
    input("query", "Title or description", f.query ?? searchText) +
    '<div class="two">' +
    input("kind", "Listing type", f.kind ?? (kinds.includes(section) ? section : ""), kinds) +
    input("category", "Category", f.category, ["", ...categories]) +
    input("minimum", "Minimum price · INR", f.minimum, "number") +
    input("maximum", "Maximum price · INR", f.maximum, "number") +
    input("condition", "Condition", f.condition, ["", "New", "Like new", "Good", "Fair", "Needs repair"]) +
    input("pickup", "Pickup location", f.pickup) +
    "</div>" + submit("Apply filters") + "</form>");
  for (const field of sheet.querySelectorAll("input[type=number]")) {
    field.min = "0";
    field.max = "99999999";
  }
};
async function loadProducts(filters, stack) {
  const next = await action("search", {filters, before: stack.at(-1)});
  productPage = next;
  productFilters = filters;
  cursors = stack;
  await go("Products");
}
forms.products = async (data) => {
  data.college = selectedCampus;
  await loadProducts(Object.fromEntries(Object.entries(data).filter(([, v]) => v !== "")), []);
};
actions.nextProducts = () => loadProducts(productFilters, [...cursors, productPage.next]);
actions.prevProducts = () => loadProducts(productFilters, cursors.slice(0, -1));
views.Products = () => {
  const listings = productPage.ids.map(listingById).filter(x => x && available(x));
  return row(title("Filtered products"), btn("advanced", "Edit filters", "sliders-horizontal"),
    btn("go:Market", "Clear filters", "rotate-ccw"),
    btn("nameFilters", "Save filters", "bookmark")) +
    row(...Object.entries(productFilters).map(([k,v]) => tag(k + " · " + v))) +
    compareTray() + itemGrid(listings) +
    row(cursors.length ? btn("prevProducts", "Previous page", "arrow-left") : "",
      tag("Page " + (cursors.length + 1)),
      productPage.next ? btn("nextProducts", "Next page", "arrow-right") : "");
};

actions.nameFilters = () => modal("Save filters",
  '<form id="saveFilters">' + input("name", "Filter name", "", "text", true) +
  submit("Save filter set") + "</form>");
forms.saveFilters = async ({name}) => {
  await action("filter_save", {name, filters: productFilters});
  await sync();
  sheet.close();
  toast("Available in Saved");
};
function savedProductFilters() {
  if (!campus().filters.length) return "";
  return title("Saved product filters") + campus().filters.map(f =>
    row(btn("reuse:" + f.id, f.name, "sliders-horizontal", "active"),
      btn("forget:" + f.id, "Remove", "trash-2"))
  ).join("");
}
actions.reuse = (id) => {
  const saved = campus().filters.find(f => f.id === +id);
  const filters = JSON.parse(saved.criteria);
  selectedCampus = filters.college || "";
  return loadProducts(filters, []);
};
actions.forget = async (id) => {
  if (!await ask("Remove this saved filter set?", "Remove")) return;
  await action("filter_remove", {id: +id});
  await sync();
};

function priceChart(records) {
  if (records.length < 2) return "<p>No price changes yet.</p>";
  const prices = records.map(x => x.price).reverse();
  const min = Math.min(...prices), max = Math.max(...prices);
  const points = prices.map((price, i) =>
    [5 + (i * 310 / (prices.length - 1)), 78 - 68 * (price - min) / (max - min || 1)].join(","));
  return '<p>Low ' + inr(min) + ' · High ' + inr(max) + '</p>' +
    '<svg style="width:100%;height:auto;color:var(--accent)" aria-hidden="true" viewBox="0 0 320 88">' +
    '<polyline points="' + points.join(" ") + '" fill="none" stroke="currentColor" stroke-width="3"/></svg>';
}
function watchForm(id, watch) {
  return '<details' + (watch ? " open" : "") + '><summary>Price alert' +
    (watch ? " · " + inr(watch.target) : "") + '</summary>' +
    '<form id="target" data-id="' + id + '">' +
    input("target", "Notify me once at or below (INR)", watch?.target, "number", true) +
    submit(watch ? "Change price alert" : "Set price alert") +
    (watch ? btn("stopWatch:" + id, "Remove price alert") : "") +
    "</form></details>";
}
async function watchPrice(id, target) {
  await action("watch", {id: +id, target});
  await actions.item(id);
}
forms.target = (d, form) => watchPrice(form.dataset.id, d.target);
actions.stopWatch = (id) => watchPrice(id, 0);
