// Discovery filtering uses self-reported colleges. It never changes permissions.
let selectedCampus = "";
const collegeOf = (p) => (JSON.parse(p.profile).college || "").trim();
const onCampus = (id) => !selectedCampus || collegeOf(person(id)) === selectedCampus;
function campusPicker() {
  const colleges = [...new Set(S.people.map(collegeOf).filter(Boolean))].sort();
  if (!colleges.includes(selectedCampus)) selectedCampus = "";
  return '<select id="college" aria-label="Filter discovery by campus">' +
    '<option value="">All campuses</option>' +
    colleges.map((name) => '<option ' + (name === selectedCampus ? 'selected' : '') +
      ' value="' + esc(name) + '">' + esc(name) + '</option>').join("") +
    "</select>";
}
document.addEventListener("change", (e) => {
  if (e.target.id !== "college") return;
  selectedCampus = e.target.value;
  searchText = $("#universal input").value;
  render();
  $("#college").focus();
});
const mainLinks = ["Home", "Explore", "Market", "Projects", "Services",
  "Opportunities", "Community", "Messages", "Workspace", "Orders", "Saved", "Profile"];
function sidebar() {
  return '<nav class="rail" aria-label="Main">' +
    mainLinks.map((key) => btn("go:" + key, channelName(key), nav[key],
      page === key ? "active" : "plain")).join("") +
    btn("commands", "Jump to", "command") + btn("menu", "More", "ellipsis") + "</nav>";
}
function discoveryBar() {
  const filterable = ["Home", "Explore", "Projects", "Market", "Services",
    "Community", "Opportunities", "People", "Search"].includes(page);
  return '<div class="find">' + campusSearch() + (filterable ? campusPicker() : "") + "</div>";
}
views.Saved = () =>
  title("Saved items") + itemGrid(items().filter((x) => x.saved)) +
  title("Saved projects") + cards(S.projects.filter((p) => p.saved)) +
  title("Saved searches") + ((settings().searches || []).length
    ? row(...settings().searches.map((s, i) => btn("recall:" + i, s, "search")))
    : empty("Save a search to revisit it here."));

const destinations = () => Object.keys(nav).filter((key) =>
  Object.hasOwn(views, key) && (key !== "Admin" || S.me.admin)
);
function linkedPage() {
  return Object.keys(nav).find((name) =>
    name !== "Admin" && location.hash === "#/" + encodeURIComponent(name)
  );
}
function pageLink(name) {
  return "#/" + encodeURIComponent(name);
}
function recordRoute() {
  // Do not expose conversation identifiers, form values or search terms in URLs.
  const name = {Conversation: "Messages", Team: "Workspace", Search: "Explore"}[page] || page;
  if (!destinations().includes(name)) return;
  const hash = pageLink(name);
  if (location.hash !== hash) history.pushState(null, "", hash);
}
window.addEventListener("popstate", () => {
  if (!S || location.hash.startsWith("#listing-") || location.hash === "#main") return;
  const next = linkedPage() || "Home";
  if (next !== page || sheet.open) go(next, 0, false).catch((e) => toast(e.message));
});
function breadcrumbs() {
  if (page === "Home") return "";
  return '<nav aria-label="Breadcrumb" class="crumbs">' +
    btn("go:Home", "Home", "house", "link") + icon("chevron-right") +
    '<span aria-current="page">' + esc(channelName(page)) + "</span></nav>";
}
actions.commands = () => {
  if (sheet.open || document.querySelector("dialog[open]")) return;
  modal("Jump to", '<input id="jump" aria-label="Find a page" placeholder="Search pages…">' +
    '<div class="stack" id="results"></div>');
  const input = $("#jump"), results = $("#results");
  function filter() {
    const query = input.value.trim().toLowerCase();
    const matches = destinations().filter(key =>
      channelName(key).toLowerCase().includes(query)
    );
    results.innerHTML = matches.map((key) => btn(
      key === "Create" ? "compose" : "go:" + key, channelName(key), nav[key]
    )).join("") || empty("No matching pages");
    icons();
  }
  filter();
  input.oninput = filter;
  input.focus();
};
document.addEventListener("keydown", (e) => {
  if (!S || e.isComposing) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    if (!busy) actions.commands();
    return;
  }
  if (!sheet.open || !$("#jump")) return;
  const buttons = [...sheet.querySelectorAll("#results button")];
  if (!buttons.length) return;
  if (e.key === "Enter" && e.target === $("#jump")) {
    e.preventDefault();
    buttons[0].click();
  }
  if (["ArrowDown", "ArrowUp"].includes(e.key)) {
    e.preventDefault();
    const i = buttons.indexOf(e.target);
    const pos = e.key === "ArrowDown" ? i + 1 : i < 0 ? buttons.length - 1 : i - 1;
    buttons[(pos + buttons.length) % buttons.length].focus();
  }
});
