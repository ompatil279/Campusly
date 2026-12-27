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
    btn("menu", "More", "ellipsis") + "</nav>";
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
