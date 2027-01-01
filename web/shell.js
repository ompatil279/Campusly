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
const savedScopes = {all:"All saved", open:"Available", soon:"Next 7 days", closed:"Unavailable"};

function savedEntries(query = "") {
  const start = Date.parse(today());
  const words = query.trim().toLowerCase().split(/\s+/);
  const entries = [];
  function add(value, project, title, date, open, fields) {
    const text = [title, ...fields].join(" ").toLowerCase();
    if (!words.every(word => text.includes(word))) return;
    const days = (Date.parse(date) - start) / 86400000;
    entries.push({value, project, title, date, open, days, soon:open && days >= 0 && days < 7});
  }
  for (const x of items()) {
    if (x.saved) add(x, false, x.title, x.expires, available(x), [x.category, x.kind, x.description]);
  }
  for (const p of S.projects) {
    if (p.saved) add(p, true, p.t.title, p.t.deadline,
      p.state === "Published" && p.t.deadline >= today(),
      [p.t.skills, p.t.category, p.t.description, "project"]);
  }
  return entries;
}

function savedAgenda(entries) {
  return '<div class="saved-agenda">' + entries.slice().sort((a,b) => a.days - b.days).map(e => {
    const when = e.days === 0 ? "Today" : e.days === 1 ? "Tomorrow" : "In " + e.days + " days";
    const type = e.project ? "Project" : e.value.kind;
    return `<button type="button" data-act="${e.project ? "details" : "item"}:${e.value.id}">
      <span class="saved-date">${when}<small>${esc(e.date)}</small></span>
      <span><small>${esc(type)} · ${e.project ? "Due" : "Expires"}</small><b>${esc(e.title)}</b></span>
      ${icon("arrow-up-right")}</button>`;
  }).join("") + "</div>";
}

function savedResults(query, scope) {
  const entries = savedEntries(query);
  const groups = {all:entries, open:entries.filter(e => e.open),
    soon:entries.filter(e => e.soon), closed:entries.filter(e => !e.open)};
  const selected = groups[scope];
  const listings = selected.filter(e => !e.project).map(e => e.value);
  const projects = selected.filter(e => e.project).map(e => e.value);
  const controls = Object.entries(savedScopes).map(([key,label]) =>
    `<button type="button" data-act="savedScope:${key}" aria-pressed="${key === scope}">
      <span>${label}</span><strong>${groups[key].length}</strong></button>`).join("");
  const content = !selected.length ? empty("No bookmarks here. Try another filter or save a listing or project.") :
    scope === "soon" ? savedAgenda(selected) :
      (listings.length ? title("Saved items") + itemGrid(listings) : "") +
      (projects.length ? title("Saved projects") + cards(projects) : "");
  return '<div class="saved-scopes" role="group" aria-label="Filter bookmarks">' + controls +
    '</div><small role="status">' + selected.length + (selected.length === 1 ? " bookmark" : " bookmarks") +
    (scope === "soon" ? " · Today and the following six days, UTC" : "") + '</small>' + content;
}

views.Saved = () => {
  // Restore only the current member's controls on a live refresh.
  const previous = $("#savedHub");
  const same = previous?.dataset?.member === String(S.me.id);
  const query = same ? $("#savedQuery").value : "";
  const scope = same ? previous.dataset.scope : "all";
  return `<section class="stack" id="savedHub" data-member="${S.me.id}" data-scope="${scope}">
    <div class="saved-banner"><div><small>YOUR SHORTLIST</small><h2>Saved</h2></div>
      ${btn("budgetPlan", "Plan a budget", "calculator", "active")}
      <div class="saved-search">${icon("search")}<input type="search" id="savedQuery"
        aria-label="Search saved listings and projects" placeholder="Search titles, categories or skills" value="${esc(query)}">
        ${btn("resetShelf","Reset")}</div></div>
    <div class="stack" id="savedResults">${savedResults(query,scope)}</div></section>` +
    savedProductFilters() + title("Saved searches") + ((settings().searches || []).length
      ? row(...settings().searches.map((s,i) => btn("recall:" + i, s, "search")))
      : empty("Save a search to revisit it here."));
};
function refreshShelf(scope) {
  const hub = $("#savedHub");
  if (!hub || hub.dataset.member !== String(S.me.id) || !Object.hasOwn(savedScopes, scope)) return;
  hub.dataset.scope = scope;
  take = 12;
  $("#savedResults").innerHTML = savedResults($("#savedQuery").value, scope);
  icons();
}
document.addEventListener("input", e => {
  if (e.target.id === "savedQuery") refreshShelf($("#savedHub").dataset.scope);
});
actions.savedScope = key => {
  if (!Object.hasOwn(savedScopes,key)) return;
  refreshShelf(key);
  $(`[data-act="savedScope:${key}"]`)?.focus({preventScroll:true});
};
actions.resetShelf = () => {
  $("#savedQuery").value = "";
  refreshShelf("all");
  $("#savedQuery").focus();
};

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
