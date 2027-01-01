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
  savedProductFilters() + row(title("Saved items"), btn("budgetPlan", "Plan a budget", "calculator", "active")) + itemGrid(items().filter((x) => x.saved)) +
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
  const name = {Conversation: "Messages", Team: "Workspace", Search: "Explore", Products: "Market"}[page] || page;
  if (!destinations().includes(name)) return;
  const hash = pageLink(name);
  if (location.hash !== hash) history.pushState(null, "", hash);
}
window.addEventListener("popstate", () => {
  if (!S || /^#(listing|store|passport)-/.test(location.hash) || location.hash === "#main") return;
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

// Store only named pages, scoped to the current account on this device.
function recentPages() {
  try {
    const names = JSON.parse(localStorage.getItem("pages:" + S.me.id) || "[]");
    return names.filter(n => mainLinks.includes(n) && n !== page && n !== "Home").slice(0, 4);
  } catch {
    return [];
  }
}
function rememberPage() {
  if (!mainLinks.includes(page) || page === "Home") return;
  try {
    localStorage.setItem("pages:" + S.me.id, JSON.stringify([page, ...recentPages()].slice(0, 4)));
  } catch {
    // Storage is optional.
  }
}
function menuContent() {
  const recent = recentPages();
  return densityControl() + (recent.length ?
    '<div><h3>Recent pages</h3><div class="row">' +
    recent.map(name => btn("go:" + name, channelName(name), nav[name], "active")).join("") +
    "</div></div>" : "") +
    "<nav>" + links(true) + "</nav>";
}

// Swipe only from the title of a navigation sheet, never a form or chat.
let swipe;
sheet.addEventListener("touchstart", (e) => {
  swipe = null;
  if (e.touches.length !== 1 || !sheet.querySelector(".creation, nav") ||
      !e.target.closest("#sheet-title") || sheet.querySelector("form")) return;
  const touch = e.touches[0];
  swipe = {x: touch.clientX, y: touch.clientY, target: e.target};
}, {passive: true});
sheet.addEventListener("touchend", (e) => {
  const start = swipe;
  swipe = null;
  if (!start?.target.isConnected || !e.changedTouches.length) return;
  const {clientX, clientY} = e.changedTouches[0];
  if (clientY - start.y > 75 && Math.abs(clientX - start.x) < 45) sheet.close();
});
sheet.addEventListener("touchcancel", () => { swipe = null; });

// Preserve unsent form values when network connectivity changes.
function networkNotice(){
  const notice=$("#connection");
  if(!navigator.onLine){
    notice.textContent="Offline · Changes can’t be sent";
    return;
  }
  notice.textContent="";
  if(S && !busy && !sheet.open) sync(true).catch(e=>toast(e.message));
}
window.addEventListener("offline",networkNotice);
window.addEventListener("online",networkNotice);
if(!navigator.onLine) networkNotice();
function fitKeyboard(){
  const v=window.visualViewport;
  if(!v || v.scale!==1) return;
  sheet.style.setProperty("--visible-height",Math.floor(v.height)+"px");
  sheet.style.setProperty("--visible-top",Math.floor(v.offsetTop)+"px");
}
window.visualViewport?.addEventListener("resize",fitKeyboard);
window.visualViewport?.addEventListener("scroll",fitKeyboard);
fitKeyboard();

// Standalone browsers without a native pull gesture can refresh read-only lists.
let pullStart;
root.addEventListener("touchstart",e=>{
  pullStart=undefined;
  if(!S || scrollY || e.touches.length!==1 || !matchMedia("(display-mode: standalone)").matches ||
    !["Market","Community","Orders"].includes(page) ||
    e.target.closest("button,a,form,select,textarea,input,dialog")) return;
  pullStart=e.touches[0];
},{passive:true});
root.addEventListener("touchcancel",()=>{pullStart=undefined;});
root.addEventListener("touchend",e=>{
  const start=pullStart,end=e.changedTouches[0];
  pullStart=undefined;
  if(start && end && !scrollY && !busy && !sheet.open &&
     end.clientY-start.clientY>100 && Math.abs(end.clientX-start.clientX)<35)
    run(async()=>{await sync();toast("Updated");});
});
