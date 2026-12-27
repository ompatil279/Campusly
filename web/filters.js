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
    itemGrid(listings) +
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
