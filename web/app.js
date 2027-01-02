const $ = (s) => document.querySelector(s),
  root = $("#app"),
  sheet = $("#sheet");
let S,
  R,
  rid = 0,
  page = "Home",
  mode = "welcome",
  socket,
  timer,
  epoch = 0,
  reply = 0,
  filter = {},
  busy = false;
const esc = (x) =>
  String(x ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const icon = (n) => (n ? '<i data-lucide="' + n + '"></i>' : "");
const iconNames = {searchNow: "Search", dismiss: "Close dialog", frontMenu: "Open menu"};
const btn = (a, t, i = "", cl = "plain") =>
  '<button type="button" class="' +
  cl +
  '" data-act="' +
  esc(a) +
  '" aria-label="' +
  esc(t || iconNames[a] || i) +
  '" title="' +
  esc(t ? "" : iconNames[a] || i) +
  '">' +
  icon(i) +
  (t ? esc(t) : "") +
  "</button>";
const submit = (t) => '<button class="primary">' + esc(t) + "</button>";
const tag = (t) => '<span class="tag">' + esc(t) + "</span>";
const empty = (t) => '<div class="empty">' + esc(t) + "</div>";
const row = (...items) => '<div class="row">' + items.join("") + "</div>";
const input = (k, l, v = "", type = "text", required = false) =>
  "<label>" +
  esc(l) +
  (required ? " *" : "") +
  (Array.isArray(type)
    ? '<select name="' +
      k +
      '">' +
      type
        .map(
          (o) =>
            "<option " +
            (o === v ? "selected" : "") +
            ">" +
            esc(o) +
            "</option>",
        )
        .join("") +
      "</select>"
    : type === "area"
      ? '<textarea name="' +
        k +
        '" ' +
        (required ? "required" : "") +
        ">" +
        esc(v) +
        "</textarea>"
      : '<input name="' +
        k +
        '" type="' +
        type +
        '" value="' +
        esc(v) +
        '" ' +
        (type === "number" ? 'min="1" ' : "") +
        (required ? "required" : "") +
        ">") +
  "</label>";
const brand = '<div class="brand">' + icon("layers-3") + "Campusly</div>";
const art =
  '<img class="art" src="/folder.svg" alt="" width="560" height="345">';
const themeControl = () =>
  '<button type="button" class="plain theme" aria-label="Toggle dark mode" data-act="theme">' +
  icon("moon") +
  icon("sun") +
  "</button>";
const icons = () => {
  lucide.createIcons();
  appearance.apply();
};
const person = (id) =>
  S.people.find((x) => x.id === id) || {
    name: "Unavailable member",
    profile: "{}",
  };
const project = (id) => S.projects.find((x) => x.id === id);
const stamp = (t) =>
  new Date(t * 1000).toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
const title = (t) => "<h2>" + esc(t) + "</h2>";
const actions = {},
  forms = {},
  views = {};
function toast(t) {
  clearTimeout(timer);
  const el = sheet.open ? $("#feedback") : $("#toast");
  el.textContent = t;
  timer = setTimeout(() => (el.textContent = ""), 6000);
}
// Keep the underlying sheet mounted so cancelling preserves unsaved fields.
function ask(question, action) {
  const dialog = $("#decision");
  if (dialog.open) return Promise.resolve(false);
  const [back, proceed] = dialog.querySelectorAll("button");
  $("#question").textContent = question;
  proceed.textContent = action;
  dialog.returnValue = "";
  back.onclick = () => dialog.close("cancel");
  proceed.onclick = () => dialog.close("yes");
  return new Promise((resolve) => {
    dialog.onclose = () => resolve(dialog.returnValue === "yes");
    dialog.showModal();
  });
}
function modal(t, html) {
  sheet.innerHTML =
    '<div class="stack"><div class="row between">' +
    '<h2 id="sheet-title">' + esc(t) + "</h2>" +
    btn("dismiss", "", "x") +
    '</div><div id="feedback" role="alert" class="error"></div>' +
    html +
    "</div>";
  if (!sheet.open) sheet.showModal();
  sheet.scrollTop = 0;
  icons();
}
async function api(path, data) {
  const opt = data
    ? {
        method: "POST",
        headers: {
          "X-Pact": "1",
          ...(data instanceof FormData
            ? {}
            : { "Content-Type": "application/json" }),
        },
        body: data instanceof FormData ? data : JSON.stringify(data),
      }
    : {};
  const res = await fetch("/" + path, opt),
    x = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401) {
      S = null;
      sheet.close();
      render();
    }
    throw Error(
      typeof x.detail === "string"
        ? x.detail
        : "Request failed (" + res.status + "). Please retry.",
    );
  }
  return x;
}
const act = (name, d = {}) => api("do/" + name, d);
async function run(fn) {
  if (busy) return;
  busy = true;
  try {
    await fn();
  } catch (e) {
    toast(e.message);
  } finally {
    busy = false;
  }
}
document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (!el) return;
  const [name, ...args] = el.dataset.act.split(":");
  run(() => actions[name](...args));
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  run(() => forms[f.id](Object.fromEntries(new FormData(f)), f));
});
function auth() {
  if (mode === "welcome") {
    root.innerHTML = landing();
    animateHero();
    return;
  }
  const login = mode === "login",
    reg = mode === "register",
    reset = mode === "reset",
    recovery = mode === "recover";
  root.innerHTML =
    '<header><div class="bar">' +
    '<button class="plain" type="button" data-act="front">' +
    brand +
    "</button>" +
    themeControl() +
    "</div></header>" +
    '<main id="main" tabindex="-1" class="auth"><div class="cover">' +
    "<h1>Find your people.<br><em>Build together.</em></h1><p>Post a project, agree on a budget and work together from the first idea to delivery.</p>" +
    art +
    '</div><section class="stack"><h2>' +
    {
      login: "Welcome back",
      register: "Join Campusly",
      recover: "Recover access",
      reset: "Reset password",
    }[mode] +
    '</h2><form id="auth">' +
    (reg ? input("name", "Full name", "", "text", true) : "") +
    (reset
      ? input("code", "Email code", "", "text", true)
      : input("email", "Email address", "", "email", true)) +
    (recovery
      ? ""
      : input(
          "password",
          login ? "Password" : "Password · 10+ characters",
          "",
          "password",
          true,
        )) +
    submit(
      login
        ? "Sign in"
        : reg
          ? "Create account"
          : reset
            ? "Reset password"
            : "Send recovery code",
    ) +
    "</form>" +
    (google && (login || reg)
      ? '<a class="btn" href="/google">Continue with Google</a>'
      : "") +
    row(
      login ? btn("mode:recover", "Forgot password?") : "",
      btn(
        login ? "mode:register" : "mode:login",
        login ? "Create account" : "Back to sign in",
        "",
        "active",
      ),
    ) +
    "</section></main>";
}
actions.mode = (m) => {
  sheet.close();
  mode = m;
  scrollTo(0, 0);
  render();
};
forms.auth = async (d) => {
  await api("auth/" + mode, d);
  if (["reset", "recover"].includes(mode)) {
    mode = mode === "reset" ? "login" : "reset";
    render();
    return;
  }
  mode = "welcome";
  const selling = afterLogin === "Sell";
  if (afterLogin === "Home") afterLogin = linkedPage() || "Home";
  page = selling ? "Market" : views[afterLogin] ? afterLogin : "Home";
  rid = 0;
  afterLogin = "Home";
  await sync();
  if (!/^#(listing|store|passport)-/.test(location.hash)) history.replaceState(null, "", page === "Home" ? location.pathname : pageLink(page));
  if (selling) actions.newItem("Sale");
  connect();
};
actions.logout = async () => {
  await api("auth/logout", {});
  history.replaceState(null, "", location.pathname);
  location.reload();
};
actions.dismiss = () => {
  sheet.close();
  // Let the next action run while the order list refreshes. Live sync
  // respects newer navigation, open dialogs and pending edits.
  if (S && page === "Orders") sync(true).catch(e => toast(e.message));
};
actions.theme = () => appearance.toggle("theme");
actions.density = () => appearance.toggle("density");
const densityControl = () =>
  btn("density", "Compact spacing", "list", "plain density");
const nav = {
  Market: "shopping-bag",
  Projects: "folders",
  Saved: "bookmark",
  Services: "briefcase-business",
  Orders: "package",
  Opportunities: "calendar",
  People: "users",
  Community: "messages-square",
  Home: "house",
  Explore: "compass",
  Create: "circle-plus",
  "My projects": "folders",
  Proposals: "file-text",
  Messages: "messages-square",
  Workspace: "columns-3",
  Payments: "wallet",
  Notifications: "bell",
  Profile: "user-round",
  Admin: "shield",
};
function links(all = false) {
  return Object.keys(nav)
    .filter((n) => n !== "Admin" || S.me.admin)
    .map((n) =>
      btn(
        n === "Create" ? "compose" : "go:" + n,
        channelName(n),
        nav[n],
        (page === n ? "active" : "plain") +
          (!all &&
          ["Home", "Explore", "Create", "Messages", "Profile"].includes(n)
            ? " mobile"
            : ""),
      ),
    )
    .join("");
}
function render() {
  if (!S) {
    auth();
    icons();
    return;
  }
  const alerts = S.events.filter((x) => !x.seen).length;
  root.innerHTML =
    '<header class="member"><div class="bar">' +
    '<button type="button" class="brand plain" data-act="go:Home" aria-label="Campusly home">' +
    icon("layers-3") +
    "Campusly</button>" +
    discoveryBar() +
    '<div class="tools">' +
    btn("compose", "Create", "plus", "primary quick") +
    themeControl() +
    '<button type="button" data-act="go:Notifications" aria-label="Notifications" class="plain alerts">' +
    icon("bell") +
    (alerts ? "<span>" + alerts + "</span>" : "") +
    "</button>" +
    '<button type="button" class="avatar" data-act="go:Profile" aria-label="Your profile">' +
    esc(S.me.name.trim().slice(0, 1).toUpperCase()) +
    "</button>" +
    btn("menu", "", "menu", "plain") +
    "</div></div></header>" +
    '<nav class="dock" aria-label="Mobile">' +
    links() +
    "</nav>" +
    '<div class="shell">' + sidebar() +
    '<main id="main" tabindex="-1" class="stack content">' +
    breadcrumbs() + views[page]() +
    assistant() +
    "</main></div>";
  icons();
  openLink();
  if ($(".chat")) $(".chat").scrollTop = $(".chat").scrollHeight;
}
actions.menu = () => modal("Navigate", menuContent());
async function go(n, id = 0, push = true) {
  sheet.close();
  if (
    ["Market", "Opportunities", "Services", "Community", "Search"].includes(n)
  ) {
    section = "All";
    if (n !== "Search") searchText = "";
  }
  page = n;
  rid = Number(id);
  reply = 0;
  await sync();
  if (push) recordRoute();
  if (matchMedia("(prefers-reduced-motion: no-preference)").matches) {
    $("#main")?.animate([{opacity:.75, transform:"translateY(4px)"},{opacity:1,transform:"none"}],{duration:150,easing:"ease-out"});
    $(".rail .active")?.animate([{transform:"translateX(-4px)"},{transform:"none"}],{duration:140});
  }
  rememberPage();
  scrollTo(0, 0);
}
actions.go = go;
async function sync(live = false) {
  const token = ++epoch;
  const data = await api("state?compact_orders=true");
  data.projects.forEach((p) => (p.t = JSON.parse(p.terms)));
  const detail = rid
    ? await api((page === "Team" ? "team/" : "room/") + rid)
    : null;
  if (token !== epoch) return;
  S = data;
  R = detail;
  if (
    live &&
    (sheet.open ||
      busy ||
      page === "Create" ||
      document.activeElement?.matches(
        "input:not(#message input),textarea,select",
      ) ||
      $("main details[open] form") ||
      [
        ...document.querySelectorAll(
          "main form:not(#message) input,main textarea",
        ),
      ].some((el) => el.value && el.value !== el.defaultValue))
  )
    return;
  const draft = $("#message input")?.value,
    focused = document.activeElement === $("#message input");
  render();
  if (live && $("#message input")) {
    $("#message input").value = draft || "";
    if (focused) $("#message input").focus();
  }
}
function connect() {
  if (!S || socket?.readyState < 2) return;
  socket = new WebSocket(
    (location.protocol === "https:" ? "wss" : "ws") +
      "://" +
      location.host +
      "/live",
  );
  socket.onmessage = (e) => {
    if (e.data === "board:" + rid || e.data === "sync") refreshBoard();
    if (e.data === "sync") {
      const thread = $("#talk")?.dataset.id;
      if (sheet.open && thread && !busy) {
        api("thread/" + thread)
          .then((msgs) => {
            if ($("#talk")?.dataset.id === thread) {
              markChannel("order",thread,msgs);
              $("#dealMessages").innerHTML = olderChannel("order",thread,msgs) + threadHTML(msgs);
              $("#dealMessages").scrollTop = $("#dealMessages").scrollHeight;
            }
          })
          .catch((e) => toast(e.message));
      }
      if (!busy && !sheet.open) sync(true).catch((e) => toast(e.message));
    } else if (e.data === "typing:" + rid && $("#typing")) {
      $("#typing").textContent = "Typing…";
      setTimeout(() => {
        if ($("#typing")) $("#typing").textContent = "";
      }, 2500);
    }
  };
  socket.onclose = () => {
    if (S) setTimeout(connect, 3000);
  };
  socket.onopen = () => {
    socket.send("ping");
    refreshBoard();
    if (!busy) sync(true).catch((e) => toast(e.message));
  };
}
setInterval(() => {
  if (socket?.readyState === 1) socket.send("ping");
}, 20000);
function bio(id) {
  const u = person(id),
    p = JSON.parse(u.profile),
    reviews = S.reviews.filter((x) => x.target === id);
  return (
    '<section class="stack">' +
    row(
      /^https:\/\//.test(p.photo)
        ? '<img referrerpolicy="no-referrer" class="avatar" alt="" src="' +
            esc(p.photo) +
            '">'
        : "",
      title(u.name),
      u.verified ? tag("Verified") : "",
      tag(p.availability || "Member"),
    ) +
    profileFields
      .filter((k) => k !== "photo")
      .map((k) =>
        p[k]
          ? "<div><small>" +
            k.toUpperCase() +
            "</small><div>" +
            esc(p[k]) +
            "</div></div>"
          : "",
      )
      .join("") +
    reviews
      .map(
        (x) =>
          "<p>" +
          esc(person(x.u).name) +
          " · " +
          JSON.parse(x.scores)[6] +
          "/5 · " +
          esc(x.body) +
          "</p>",
      )
      .join("") +
    "</section>"
  );
}
views.Profile = () =>
  '<div class="card stack">' +
  bio(S.me.id) +
  row(
    btn("editProfile", "Edit profile", "pencil", "primary"),
    btn("verify", "Verify email", "mail"),
    btn("logout", "Sign out", "log-out"),
  ) +
  "<small>" +
  esc(S.me.email) +
  (S.mail ? "" : " · Email service offline") +
  "</small></div>" +
  title("Member directory") +
  row(
    ...S.people
      .filter((x) => x.id !== S.me.id)
      .map((x) => btn("member:" + x.id, x.name, "user", "active")),
  );
actions.member = (id) =>
  modal(
    "Member profile",
    bio(+id) +
    btn("passport:" + id, "View Passport", "user", "active") +
      row(
        btn(
          "block:" + id,
          S.blocks.some((b) => b.b === +id) ? "Unblock" : "Block",
        ),
        btn("report:" + id, "Report"),
      ),
  );
actions.block = async (id) => {
  await act("block", { id: +id });
  sheet.close();
  await sync();
};
actions.report = async (id) => {
  const body = prompt("Describe the issue");
  if (body) {
    await act("report", { id: +id, body });
    sheet.close();
    toast("Report submitted");
  }
};
actions.editProfile = () => {
  let p = JSON.parse(S.me.profile);
  modal(
    "Edit public profile",
    '<form id="profile">' +
      input("name", "Display name", S.me.name) +
      profileFields
        .map((k) =>
          input(
            k,
            k === "photo" ? "Profile photo · HTTPS URL" : k,
            p[k],
            k === "photo" ? "url" : "text",
          ),
        )
        .join("") +
      input("availability", "Availability", p.availability, [
        "Available",
        "Busy",
        "Away",
      ]) +
      submit("Save changes") +
      "</form>",
  );
};
forms.profile = async ({ name, ...profile }) => {
  await act("profile", { name, profile });
  sheet.close();
  await sync();
};
actions.verify = async () => {
  await api("auth/confirm", { email: S.me.email });
  modal(
    "Verify email",
    '<form id="verify">' +
      input("code", "Code sent to your email") +
      submit("Verify") +
      "</form>",
  );
};
forms.verify = async (d) => {
  await api("auth/verify", d);
  sheet.close();
  await sync();
};

let google = false;
window.addEventListener("load", () =>
  api("options")
    .then((o) => {
      page = linkedPage() || "Home";
      google = o.google;
      publicTitles = o.showcase || {};
      return sync();
    })
    .then(connect)
    .catch((e) => {
      render();
      if (!e.message.includes("sign in")) toast(e.message);
    }),
);
const fields = {
  title: "Project title",
  category: "Category",
  description: "Description",
  scope: "Scope",
  deliverables: "Deliverables",
  budget: "Budget",
  currency: "Currency",
  pricing: "Pricing",
  deadline: "Deadline",
  skills: "Skills",
  stack: "Technology",
  difficulty: "Difficulty",
  location: "Location",
  team: "Team",
  subcategory: "Subcategory",
  functional: "Functional requirements",
  technical: "Technical requirements",
  milestones: "Payment milestones",
  revisions: "Revision limit",
  ip: "Intellectual property",
  cancellation: "Cancellation terms",
  reason: "Proposal & explanation",
};
const types = {
  currency: ["INR", "USD", "EUR", "GBP"],
  pricing: ["Negotiable", "Fixed"],
  difficulty: ["Beginner", "Intermediate", "Advanced"],
  team: ["Individual", "Team"],
  location: ["Remote", "On site", "Hybrid"],
  deadline: "date",
  budget: "number",
  description: "area",
  scope: "area",
  reason: "area",
};
const money = (t) =>
  t.budget
    ? new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: types.currency.includes(t.currency) ? t.currency : "INR",
        maximumFractionDigits: 0,
      }).format(+t.budget)
    : "Budget unset";
const today = () => new Date().toISOString().slice(0, 10);
const termsView = (t, base = {}) =>
  Object.entries(fields)
    .filter(([k]) => t[k] || base[k])
    .map(
      ([k, l]) =>
        '<div class="line ' +
        (Object.keys(base).length && base[k] !== t[k]
          ? !base[k]
            ? "added"
            : !t[k]
              ? "removed"
              : "changed"
          : "") +
        '"><small>' +
        l +
        "</small>" +
        (k in base && base[k] !== t[k]
          ? "<p><del>" + esc(base[k]) + "</del></p>"
          : "") +
        '<div class="copy">' +
        esc(t[k] || "Removed") +
        "</div></div>",
    )
    .join("");
let editing = 0;
function editor(t = {}, offer = false) {
  return (
    '<p>Use projects for permitted collaboration and mentoring. Never outsource graded work.</p><form id="' +
    (offer ? "offer" : "listing") +
    '"><div class="two">' +
    Object.entries(fields)
      .filter(([k]) => offer || k !== "reason")
      .map(([k, l]) => input(k, l, t[k], types[k]))
      .join("") +
    "</div>" +
    (offer
      ? offerDuration() + submit("Send proposal")
      : '<label>Visibility<select name="invite"><option value="">Public</option>' +
        S.people
          .filter((x) => x.id !== S.me.id)
          .map(
            (x) =>
              '<option value="' +
              x.id +
              '" ' +
              (project(editing)?.invite === x.id ? "selected" : "") +
              ">Invite only · " +
              esc(x.name) +
              "</option>",
          )
          .join("") +
        "</select></label>" +
        row(
          btn("preview", "Preview", "eye"),
          btn("draft", "Save draft", "save"),
          submit("Publish project"),
        )) +
    "<small>Use whole currency units. Attach reference files from the draft before publishing.</small></form>"
  );
}
views.Create = () =>
  title("Post a project") + '<div class="card">' + editor() + "</div>";
actions.preview = () =>
  modal(
    "Project preview",
    termsView(Object.fromEntries(new FormData($("#listing")))),
  );
actions.editListing = (id) => {
  editing = +id;
  modal("Edit project", editor(project(+id).t));
};
async function saveListing({ invite, ...terms }, draft = false) {
  const { p } = await act(draft ? "draft" : "publish", {
    p: sheet.open ? editing : 0,
    invite,
    terms,
  });
  await go("My projects");
  await actions.details(p);
}
actions.draft = () =>
  saveListing(Object.fromEntries(new FormData($("#listing"))), true);
forms.listing = (d) => saveListing(d);
function cards(items) {
  return items.length
    ? '<div class="grid listings">' +
        items
          .map((p) => {
            const t = p.t,
              own = p.owner === S.me.id;
            return (
              '<article class="card stack"><div class="row between">' +
              tag(
                p.state === "Published" && t.deadline < today()
                  ? "Expired"
                  : own
                    ? p.state
                    : t.category,
              ) +
              btn(
                "save:" + p.id,
                "",
                "bookmark",
                p.saved ? "active" : "plain",
              ) +
              '</div><div class="stack"><h3>' +
              esc(t.title) +
              "</h3><p>" +
              esc(t.description?.slice(0, 140)) +
              "</p>" +
              row(
                ...(t.skills || "")
                  .split(",")
                  .filter(Boolean)
                  .slice(0, 4)
                  .map(tag),
              ) +
              "<small>" +
              esc(person(p.owner).name) +
              " · " +
              p.proposals +
              " proposals · " +
              esc(t.deadline || "No deadline") +
              '</small></div><div class="row between line"><b class="money">' +
              money(t) +
              "</b>" +
              btn("details:" + p.id, "View", "arrow-up-right", "active") +
              "</div></article>"
            );
          })
          .join("") +
        "</div>"
    : empty(
        page === "Home"
          ? "New projects from other members will appear here."
          : page === "My projects"
            ? "Your drafts and published projects will appear here."
            : "No matching projects. Try a different search or clear your filters.",
      );
}
const openProjects = () =>
  S.projects.filter((p) => onCampus(p.owner) && p.state === "Published" && p.t.deadline >= today());
// Compare complete comma-separated skills so Java and JavaScript stay distinct.
function projectSkillMap(value) {
  const skills = new Map();
  for (const part of String(value || "").split(",")) {
    const label = part.trim().replace(/\s+/g, " ");
    if (label) skills.set(label.toLowerCase(), label);
  }
  return skills;
}
function projectFit(p, profile) {
  const shared = [], other = [];
  for (const [key, label] of projectSkillMap(p.t.skills)) {
    (profile.has(key) ? shared : other).push(label);
  }
  return {shared, other};
}
// The home dashboard also ranks projects through this helper.
const match = (p, profile = projectSkillMap(JSON.parse(S.me.profile).skills)) =>
  projectFit(p, profile).shared.length;
const savedOpenProjects = () => openProjects().filter(p => p.saved);
actions.pickProjects = () => {
  const saved = savedOpenProjects();
  if (saved.length < 2) {
    modal("Compare projects", "<p>Bookmark at least two open projects on this campus to compare them.</p>");
    return;
  }
  const picker = (name, label, selected) =>
    '<label>' + label + '<select name="' + name + '">' +
    (selected === undefined ? '<option value="">None</option>' : "") +
    saved.map(p => '<option value="' + p.id + '"' +
      (p === selected ? " selected" : "") + '>' + esc(p.t.title) + " · #" + p.id +
      '</option>').join("") + "</select></label>";
  modal("Compare saved projects", '<form class="stack" id="compareProjects">' +
    picker("first", "First project", saved[0]) +
    picker("second", "Second project", saved[1]) +
    picker("third", "Third project (optional)") + submit("Compare") + "</form>");
};
forms.compareProjects = ({first, second, third}) => {
  const saved = savedOpenProjects();
  const ids = [first, second];
  if (third) ids.push(third);
  const projects = ids.map(id => saved.find(p => String(p.id) === id));
  if (projects.some(p => !p) || new Set(projects).size !== projects.length) {
    $("#feedback").textContent = "Choose different projects that are still saved and open.";
    return;
  }
  const profile = projectSkillMap(JSON.parse(S.me.profile).skills);
  const start = Date.parse(today());
  const columns = projects.map(p => ({
    p, fit: projectFit(p, profile),
    days: (Date.parse(p.t.deadline) - start) / 86400000,
  }));
  const rows = [
    ["Budget", c => money(c.p.t)],
    ["Pricing", c => c.p.t.pricing],
    ["Deadline", c => c.p.t.deadline],
    ["Time left", c => c.days === 0 ? "Due today" : c.days === 1 ? "1 day" : c.days + " days"],
    ["Proposals", c => c.p.proposals],
    ["Shared skills", c => c.fit.shared.join(", ") || "None listed"],
    ["Other skills", c => c.fit.other.join(", ") || "None listed"],
    ["Difficulty", c => c.p.t.difficulty],
    ["Location", c => c.p.t.location],
    ["Deliverables", c => c.p.t.deliverables],
  ];
  modal("Project comparison",
    '<div class="project-comparison" tabindex="0" role="region" aria-label="Project details">' +
    '<table><thead><tr><th scope="col">Project</th>' +
    projects.map(p => '<th scope="col">' + esc(p.t.title) + " · #" + p.id +
      btn("details:" + p.id, "View", "", "active") + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows.map(([label, value]) => '<tr><th scope="row">' + label + "</th>" +
      columns.map(c => "<td>" + esc(value(c) ?? "—") + "</td>").join("") + "</tr>").join("") +
    "</tbody></table></div>" + btn("pickProjects", "Change projects", "columns-2"));
};
const projectShortcuts = {
  bookmarked: "Saved only",
  dueSoon: "Due within 7 days",
  unclaimed: "No proposals",
  contacted: "Contacted",
  uncontacted: "Not contacted",
};
// Calendar export stays on the device. Fold content lines by UTF-8 byte count.
function projectCalendarFile(projects) {
  return campusCalendarFile(projects.map(p => ({id:p.id, deadline:p.t.deadline, title:p.t.title, project:true})));
}

function campusCalendarFile(events) {
  const encoder = new TextEncoder();
  const fold = line => {
    let result = "", length = 0;
    for (const character of line) {
      const bytes = encoder.encode(character).length;
      if (length + bytes > 75) {
        result += "\r\n ";
        length = 1;
      }
      result += character;
      length += bytes;
    }
    return result;
  };
  const stamp = new Date().toISOString().slice(0,19).replace(/[-:]/g, "") + "Z";
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Campusly//Project deadlines//EN"];
  for (const p of events) {
    const {deadline, title} = p;
    if (!/^\d{4}-\d\d-\d\d$/.test(deadline) || !Number.isFinite(Date.parse(deadline)) ||
        new Date(deadline).toISOString().slice(0,10) !== deadline || !Number.isSafeInteger(p.id)) continue;
    const summary = String(title).replace(/[\x00-\x1f\x7f]+/g, " ").replace(/[\\;,]/g, ch => "\\" + ch);
    lines.push("BEGIN:VEVENT", "UID:" + (p.project ? "project-" : "listing-") + p.id + "@campusly.local",
      "DTSTAMP:" + stamp, "DTSTART;VALUE=DATE:" + deadline.replaceAll("-", ""),
      "CLASS:PRIVATE", "TRANSP:TRANSPARENT", "SUMMARY:" + (p.project ? "Due — " : "Expires — ") + summary, "END:VEVENT");
  }
  if (lines.length === 3) return "";
  return [...lines, "END:VCALENDAR"].map(fold).join("\r\n") + "\r\n";
}

actions.deadlineExport = () => {
  const saved = savedOpenProjects().sort((a,b) => a.t.deadline.localeCompare(b.t.deadline));
  if (!saved.length) {
    modal("Export deadlines", "<p>Bookmark an open project on this campus to export its deadline.</p>");
    return;
  }
  modal("Export deadlines",
    '<p>Choose saved projects on this campus. Each title and due date becomes an all-day calendar event. The file is a snapshot and will not sync later changes.</p>' +
    '<form id="deadlineFile"><div class="export-projects">' +
    saved.map(p => '<label><input type="checkbox" name="project" value="' + p.id +
      '" checked><span>' + esc(p.t.title) + '</span><small>' + esc(p.t.deadline) + '</small></label>').join("") +
    '</div>' + submit("Download .ics") + "</form>");
};
forms.deadlineFile = (_, form) => {
  const selected = new Set(new FormData(form).getAll("project"));
  const current = savedOpenProjects().filter(p => selected.has(String(p.id)));
  if (!selected.size || current.length !== selected.size) {
    $("#feedback").textContent = "Select at least one project that is still open and saved.";
    return;
  }
  const content = projectCalendarFile(current);
  if (!content) return toast("No valid deadlines to export.");
  downloadCampusCalendar(content, "campusly-deadlines.ics");
  sheet.close();
};

function downloadCampusCalendar(content, filename) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], {type:"text/calendar;charset=utf-8"}));
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

function projectWeek(offset = 0) {
  const start = Date.parse(today()) + offset * 7 * 86400000;
  return Array.from({length: 7}, (_, i) =>
    new Date(start + i * 86400000).toISOString().slice(0, 10));
}

function deadlineStrip(projects, days, selected) {
  const counts = new Map(days.map(d => [d, 0]));
  for (const {t} of projects) {
    if (counts.has(t.deadline)) counts.set(t.deadline, counts.get(t.deadline) + 1);
  }
  const dateLabel = (day, options) =>
    new Date(day).toLocaleDateString("en-GB", {...options, timeZone: "UTC"});
  const short = day => dateLabel(day, {day:"numeric", month:"short"});
  const total = [...counts.values()].reduce((a,b) => a + b, 0);
  const peak = Math.max(1, ...counts.values());
  const cells = days.map(day => {
    const count = counts.get(day);
    const label = short(day) + ", " + count + (count === 1 ? " deadline" : " deadlines");
    const height = Math.ceil(32 * count / peak);
    return `<button type="button" data-act="projectDay:${day}" aria-label="${esc(label)}"
      aria-pressed="${day === selected}" ${day === today() ? 'aria-current="date"' : ""}>
      <span>${dateLabel(day, {weekday:"short"})}</span><b>${day.slice(-2)}</b>
      <svg aria-hidden="true" viewBox="0 0 32 34"><rect x="1" y="${33-height}" width="30" height="${height}" rx="4"/></svg>
      <strong>${count}</strong></button>`;
  }).join("");
  return `<section class="deadline-strip" aria-label="Project deadlines">
    <div class="deadline-summary"><span>DEADLINES · UTC</span>
    <h2>${total} ${total === 1 ? "project" : "projects"} due</h2>
    <div class="row">${'<button type="button" data-act="projectWeek:back" aria-label="Previous week" ' + (filter.weekOffset ? "" : "disabled") + '>' + icon("chevron-left") + '</button>'}
    <b>${short(days[0])} – ${short(days[6])}</b>
    ${'<button type="button" data-act="projectWeek:next" aria-label="Next week">' + icon("chevron-right") + '</button>'}</div>
    ${selected ? btn("projectDay:"+selected,"Clear "+short(selected),"x") :
      filter.weekOffset ? btn("projectWeek:today","Back to today","calendar") : "<small>Select a day to filter projects</small>"}
    </div><div class="deadline-days">${cells}</div></section>`;
}

function updateProjectCalendar(changes, action) {
  readProjectSearch();
  Object.assign(filter, changes);
  render();
  $(`.deadline-days [data-act="${action}"], .deadline-summary [data-act="${action}"]:not([data-act^="projectDay:"])`)?.focus({preventScroll:true});
}
actions.projectWeek = direction => {
  const offset = filter.weekOffset || 0;
  const weekOffset = direction === "today" ? 0 : Math.max(0, offset + (direction === "next" ? 1 : -1));
  updateProjectCalendar({weekOffset, selectedDay:""}, "projectWeek:" + (weekOffset ? direction : "next"));
};
actions.projectDay = day => {
  if (!projectWeek(filter.weekOffset).includes(day)) return;
  updateProjectCalendar({selectedDay: filter.selectedDay === day ? "" : day}, "projectDay:" + day);
};

function skillDemand(projects, fitForProject, profile) {
  const counts = new Map();
  for (const p of projects) {
    const {shared, other} = fitForProject(p);
    for (const label of [...shared, ...other]) {
      const key = label.toLowerCase();
      if (!counts.has(key)) counts.set(key, {key, label, count: 0});
      counts.get(key).count++;
    }
  }
  const top = [...counts.values()].sort((a,b) =>
    b.count - a.count || a.key.localeCompare(b.key)).slice(0, 5);
  const bars = top.map(({key, label, count}) => {
    const owned = profile.has(key);
    const alt = label + " · " + count + (count === 1 ? " project" : " projects") +
      (owned ? " · On your profile" : "");
    return `<button type="button" data-act="focusSkill:${esc(encodeURIComponent(label))}"
      aria-label="${esc(alt)}" title="${esc(alt)}" aria-pressed="${filter.focusSkill === key}">
      <span>${esc(label)}</span>${owned ? icon("check") : "<i></i>"}
      <svg aria-hidden="true" viewBox="0 0 100 6" preserveAspectRatio="none">
      <rect width="100" height="6" rx="3" opacity=".18"/>
      <rect width="${100 * count / projects.length}" height="6" rx="3"/></svg>
      <b>${count}</b></button>`;
  }).join("");
  return `<section class="deadline-strip" aria-label="Skill demand">
    <div class="deadline-summary"><span>SKILLS IN YOUR RESULTS</span>
    <h2>${counts.size} ${counts.size === 1 ? "skill" : "skills"} requested</h2>
    <small>Across ${projects.length} ${projects.length === 1 ? "project" : "projects"}. Select a top skill to filter.</small>
    ${profile.size ? '<small class="row">' + icon("check") + ' On your profile</small>' : ""}
    </div><div class="demand-bars">${bars || "No skills listed in these results."}</div></section>`;
}
function discoveryPanel() {
  return filter.panel ?? (window.matchMedia?.("(max-width: 600px)").matches ? "closed" : "deadlines");
}
function readProjectSearch() {
  const form = $("#search");
  if (form) Object.assign(filter, Object.fromEntries(new FormData(form)));
}
actions.discoveryPanel = mode => {
  readProjectSearch();
  filter.panel = discoveryPanel() === mode ? "closed" : mode;
  render();
  $(`[data-act="discoveryPanel:${mode}"]`)?.focus({preventScroll:true});
};
actions.focusSkill = encoded => {
  readProjectSearch();
  const label = decodeURIComponent(encoded || "");
  const key = label.toLowerCase();
  filter.focusSkill = filter.focusSkill === key ? "" : key;
  filter.skillLabel = filter.focusSkill ? label : "";
  render();
  $(filter.focusSkill ? '[data-act="focusSkill"]' : '[data-act="discoveryPanel:skills"]')?.focus({preventScroll:true});
};

function coverageScore(fit) {
  const total = fit.shared.length + fit.other.length;
  return total ? fit.shared.length / total : -1;
}
function coverageBadge(fit) {
  const total = fit.shared.length + fit.other.length;
  const value = Math.round(100 * coverageScore(fit));
  if (!total) return "";
  const label = fit.shared.length + " of " + total + " listed skills match your profile";
  return `<span class="skill-fraction" title="${label}" aria-label="${label}" role="img">
    <svg aria-hidden="true" viewBox="0 0 36 36"><circle cx="18" cy="18" r="14"/>
    <circle cx="18" cy="18" r="14" pathLength="100" stroke-dasharray="${value} 100"/></svg>
    ${fit.shared.length}/${total} skills</span>`;
}
function projectTiles(items, profile, conversations, fits) {
  if (!items.length) return cards([]);
  return '<div class="grid listings project-tiles">' + items.map(p => {
    const fit = fits.get(p.id);
    const {shared, other} = fit;
    const days = (Date.parse(p.t.deadline) - Date.parse(today())) / 86400000;
    const due = days === 0 ? "Due today" : days === 1 ? "Due tomorrow" : days + " days left";
    const skills = [...shared, ...other];
    const chips = skills.slice(0, 4).map((skill, i) =>
      i < shared.length ? '<span class="tag" title="Matches your profile">' + icon("check") + esc(skill) + '</span>'
        : '<span class="tag neutral-skill">' + esc(skill) + '</span>').join("");
    const thread = conversations.get(p.id);
    const shortcut = thread ? btn("go:Conversation:" + thread.id,
      "Open chat · " + thread.status + (thread.unread ? " · " + thread.unread + " unread" : ""),
      "messages-square", "active project-chat") : "";
    const saveLabel = (p.saved ? "Remove bookmark for " : "Bookmark ") + p.t.title;
    return `<article class="card project-tile">
      <div class="row between"><span class="project-kind">${esc(p.t.category || "Project")}</span>
      ${profile.size ? coverageBadge(fit) : ""}
      <button type="button" class="plain" aria-label="${esc(saveLabel)}" aria-pressed="${!!p.saved}" data-act="save:${p.id}">${icon("bookmark")}</button></div>
      <div><h3>${esc(p.t.title)}</h3><small>${esc(person(p.owner).name)} · ${p.proposals} ${p.proposals === 1 ? "proposal" : "proposals"}</small></div>
      <p>${esc(p.t.description?.slice(0,140))}</p>
      <div class="row">${chips}${skills.length > 4 ? tag("+" + (skills.length - 4)) : ""}</div>
      <small class="row">${icon("calendar-days")}${due} · ${esc(p.t.deadline)}</small>
      ${shortcut}
      <div class="row between line"><b class="money">${money(p.t)}</b>${btn("details:"+p.id,"View","arrow-up-right","active")}</div>
    </article>`;
  }).join("") + "</div>";
}
views.Explore = () => {
  const end = new Date(today() + "T00:00:00Z");
  end.setUTCDate(end.getUTCDate() + 7);
  const cutoff = end.toISOString().slice(0, 10);
  const profile = projectSkillMap(JSON.parse(S.me.profile).skills);
  const contacted = new Map();
  for (const thread of S.rooms) {
    if (thread.c === S.me.id) contacted.set(thread.p, thread);
  }
  const f = filter,
    options = [
      "Newest",
      "For you",
      "Skill coverage",
      "Trending",
      "Fewest proposals",
      "High budget",
      "Urgent",
      "Saved",
    ];
  const fits = new Map();
  const fitForProject = p => {
    if (!fits.has(p.id)) fits.set(p.id, projectFit(p, profile));
    return fits.get(p.id);
  };
  let list = openProjects().filter(
    (p) =>
      ((f.sort !== "Saved" && !f.bookmarked) || p.saved) &&
      (!f.dueSoon || p.t.deadline <= cutoff) &&
      (!f.skillMatch || fitForProject(p).shared.length > 0) &&
      (!f.unclaimed || p.proposals === 0) &&
      (!f.contacted || contacted.has(p.id)) &&
      (!f.uncontacted || (p.owner !== S.me.id && !contacted.has(p.id))) &&
      (!f.search || p.terms.toLowerCase().includes(f.search.toLowerCase())) &&
      [
        "category",
        "skills",
        "stack",
        "difficulty",
        "pricing",
        "location",
        "currency",
      ].every(
        (k) => !f[k] || p.t[k]?.toLowerCase().includes(f[k].toLowerCase()),
      ) &&
      (!f.min || +p.t.budget >= +f.min) &&
      (!f.max || +p.t.budget <= +f.max) &&
      (!f.deadline || p.t.deadline <= f.deadline) &&
      (!f.after || p.created >= Date.parse(f.after) / 1000),
  );
  const days = projectWeek(f.weekOffset);
  const selected = days.includes(f.selectedDay) ? f.selectedDay : "";
  const panel = discoveryPanel();
  const inDay = p => !selected || p.t.deadline === selected;
  const demand = panel === "skills" ? skillDemand(list.filter(inDay), fitForProject, profile) : "";
  if (f.focusSkill) list = list.filter(p => {
    const fit = fitForProject(p);
    return [...fit.shared, ...fit.other].some(label => label.toLowerCase() === f.focusSkill);
  });
  const strip = panel === "deadlines" ? deadlineStrip(list, days, selected) : demand;
  if (selected) list = list.filter(inDay);
  const scores = new Map();
  for (const p of list) {
    const fit = fitForProject(p);
    scores.set(p.id, f.sort === "Skill coverage" ? coverageScore(fit) : fit.shared.length);
  }
  list.sort(
    (a, b) =>
      ({
        "Skill coverage": scores.get(b.id) - scores.get(a.id),
        "For you": scores.get(b.id) - scores.get(a.id),
        "Fewest proposals": a.proposals - b.proposals,
        Trending: b.proposals - a.proposals,
        "High budget":
          a.t.currency.localeCompare(b.t.currency) || b.t.budget - a.t.budget,
        Urgent: a.t.deadline.localeCompare(b.t.deadline),
      })[f.sort] || 0,
  );
  return (
    row(title("Explore projects"), btn("pickProjects", "Compare saved", "columns-2", "active"), btn("deadlineExport", "Export deadlines", "calendar-plus")) +
    '<div class="discovery-panel"><div class="panel-switch">' +
    [["deadlines","Deadlines","calendar-days"],["skills","Skill demand","chart-column"]].map(([mode,label,glyph]) =>
      `<button type="button" data-act="discoveryPanel:${mode}" aria-expanded="${panel === mode}">${icon(glyph)}${label}</button>`
    ).join("") + "</div>" + strip + "</div>" +
    (["For you", "Skill coverage"].includes(f.sort) && !profile.size ? "<small>Add comma-separated skills to your profile to personalize results.</small>" : "") +
    '<div class="row project-shortcuts" role="group" aria-label="Quick project filters">' +
    (f.focusSkill ? btn("focusSkill", "Clear " + f.skillLabel, "x", "active") : "") +
    (selected && panel !== "deadlines" ? btn("projectDay:" + selected, "Clear " + selected, "x", "active") : "") +
    Object.entries(profile.size || f.skillMatch ? {...projectShortcuts, skillMatch: "Matches my skills"} : projectShortcuts).map(([key, label]) => {
      const active = !!f[key] || (key === "bookmarked" && f.sort === "Saved");
      return `<button type="button" class="${active ? "active" : "plain"}" data-act="projectQuick:${key}" aria-pressed="${active}">${label}</button>`;
    }).join("") +
    "</div>" +
    '<form id="search"><div class="row"><input class="grow" name="search" aria-label="Search" placeholder="Search" title="Search projects or skills" value="' +
    esc(f.search) +
    '">' +
    submit("Search") +
    btn("clear", "Reset") +
    '</div><details><summary>Filters</summary><div class="two">' +
    [
      "category",
      "skills",
      "stack",
      "min",
      "max",
      "currency",
      "pricing",
      "difficulty",
      "location",
      "deadline",
      "after",
    ]
      .map((k) =>
        input(
          k,
          fields[k] ||
            {
              after: "Posted since",
              min: "Minimum budget",
              max: "Maximum budget",
            }[k],
          f[k],
          Array.isArray(types[k])
            ? ["", ...types[k]]
            : ["after", "deadline"].includes(k)
              ? "date"
              : "text",
        ),
      )
      .join("") +
    "</div>" +
    submit("Apply filters") +
    '</details></form><div class="project-controls">' +
    `<small role="status">${list.length} project${list.length === 1 ? "" : "s"}</small>` +
    '<select id="projectSort" aria-label="Sort projects">' +
    options.map(x => '<option' + (x === f.sort ? ' selected' : '') + '>' + x + '</option>').join("") +
    "</select></div>" +
    projectTiles(list, profile, contacted, fits)
  );
};
document.addEventListener("change", e => {
  if (e.target.id !== "projectSort") return;
  readProjectSearch();
  actions.sort(e.target.value);
  $("#projectSort")?.focus({preventScroll:true});
});
forms.search = (d) => {
  filter = { ...filter, ...d };
  render();
};
actions.projectQuick = (key) => {
  if (key !== "skillMatch" && !Object.hasOwn(projectShortcuts, key)) return;
  readProjectSearch();
  if (key === "contacted") filter.uncontacted = false;
  if (key === "uncontacted") filter.contacted = false;
  if (key === "bookmarked" && filter.sort === "Saved") {
    filter.sort = "Newest";
    filter.bookmarked = false;
  } else {
    filter[key] = !filter[key];
  }
  render();
  $(`[data-act="projectQuick:${key}"]`)?.focus({preventScroll: true});
};
actions.sort = (s) => {
  if (s === "Saved") filter.bookmarked = false;
  filter.sort = s;
  render();
};
actions.clear = () => {
  filter = {};
  render();
};
actions.save = async (id) => {
  await act("save", { p: +id });
  await sync();
};
views["My projects"] = () =>
  row(
    title("My projects"),
    btn("go:Create", "Post project", "plus", "primary"),
  ) + cards(S.projects.filter((p) => p.owner === S.me.id));
const files = (arr) =>
  arr
    .map(
      (f) =>
        '<a class="btn" href="/download/' +
        f.id +
        '" download>' +
        icon("download") +
        esc(f.name) +
        "</a>",
    )
    .join("");
const uploader = (kind, id) =>
  '<form id="upload" data-url="file/' +
  kind +
  "/" +
  id +
  '"><label>Share file · up to 5 MB<input type="file" name="file" accept=".pdf,.png,.jpeg,.jpg,.txt,.webm,.mp4" required></label>' +
  submit("Upload") +
  "</form>";
forms.upload = async (d, f) => {
  await api(f.dataset.url, new FormData(f));
  if (sheet.open) await actions.details(+f.dataset.url.split("/").pop());
  else await sync();
};
actions.details = async (id) => {
  const p = project(+id),
    own = p.owner === S.me.id,
    refs = await api("refs/" + id),
    open = p.state === "Published" && p.t.deadline >= today(),
    rooms = S.rooms.filter((x) => x.p === p.id);
  modal(
    p.t.title,
    '<div class="stack">' +
      row(
        tag(p.state),
        tag(money(p.t)),
        own ? "" : btn("member:" + p.owner, person(p.owner).name, "user"),
      ) +
      (own && open && !p.invite ? publicControl("project", p.id) : "") +
      (!own && open
        ? row(
            btn("discuss:" + id, "Discuss", "message-circle", "primary"),
            btn(
              "discuss:" + id + ":accept",
              "Propose original terms",
              "",
              "active",
            ),
            btn("discuss:" + id + ":change", "Negotiate", "", "active"),
          )
        : "") +
      rooms.map((x) => roomLink(x)).join("") +
      (own && ["Draft", "Published"].includes(p.state)
        ? row(
            !rooms.length ? btn("editListing:" + id, "Edit", "pencil") : "",
            btn("cancel:" + id, "Cancel listing", "x"),
          ) + (!rooms.length ? uploader("project", id) : "")
        : "") +
      files(refs) +
      termsView(p.t) +
      "</div>",
  );
};
actions.cancel = async (id) => {
  if (await ask("Cancel this project and all pending offers?", "Cancel project")) {
    await act("cancel", { p: +id });
    sheet.close();
    await sync();
  }
};
const room = () => S.rooms.find((x) => x.id === rid),
  listing = () => project(room().p),
  owner = () => listing().owner === S.me.id,
  other = (x) => (x.c === S.me.id ? project(x.p).owner : x.c);
const last = () => R.versions.at(-1),
  version = (id) => R.versions.find((v) => v.id === id);
const termsOf = (v) => (v ? JSON.parse(v.terms) : listing().t);
const roomLink = (x) =>
  btn(
    "go:Conversation:" + x.id,
    project(x.p).t.title +
      " · " +
      person(other(x)).name +
      " · " +
      x.status + (x.request ? " · Request" : "") + (x.muted ? " · Muted" : "") +
      (x.unread ? " (" + x.unread + " unread)" : ""),
    "messages-square",
    "card",
  );
function roomList(list) {
  return list.length
    ? list.map(roomLink).join("")
    : empty(
        "No conversations here yet. Open a project in Explore to start one.",
      );
}
views.Proposals = () =>
  title("Proposals & negotiations") +
  roomList(S.rooms.filter((x) => x.status !== "Discussion"));
views.Workspace = () =>
  title("Your workspaces") +
  roomList(S.rooms.filter((x) => x.v)) +
  title("Team chats") +
  S.groups.map((g) => btn("go:Team:" + g.r, g.title, "users", "card")).join("") + roleBoard(false);
views.Messages = () => filteredInbox();
actions.discuss = async (p, type) => {
  const { r } = await act("discuss", { p: +p });
  await go("Conversation", r);
  if (type && !last()) actions.offer(type);
};
const offerDuration = () => input("hours", "Proposal valid for · hours (1–720)", 72, "number", true);
actions.myNotes = () => modal("Private notes",
  '<form id="privateNote" data-room="' + rid + '">' +
  input("body", "Only you can see these notes. Clear to delete.", R.note, "area") +
  submit("Save private notes") + "</form>");
forms.privateNote = async (d, form) => {
  await act("private_note", {r: Number(form.dataset.room), body: d.body});
  if (rid === Number(form.dataset.room)) R.note = d.body.trim();
  sheet.close();
};
actions.offer = (type) => {
  const v = last(),
    t = termsOf(v?.status === "Pending" ? v : version(room().v));
  modal(
    type === "accept" ? "Original terms" : "Proposal",
    type === "accept"
      ? '<form id="original">' +
          termsView(listing().t) +
          offerDuration() + submit("Send original terms") +
          "</form>"
      : editor({ ...t, reason: "" }, true),
  );
};
forms.original = d => forms.offer({...listing().t, hours: d.hours});
forms.offer = async ({hours, ...terms}) => {
  await act("offer", { r: rid, v: last()?.id, hours, terms });
  sheet.close();
  await sync();
};
actions.decision = async (name, id) => {
  if (
    name === "approve" &&
    !confirm(
      "Confirm all terms of version #" +
        id +
        "? Both approvals lock the agreement.",
    )
  )
    return;
  await act(name, { r: rid, v: +id });
  await sync();
};
function negotiation() {
  const v = last(),
    pending = v?.status === "Pending",
    current = pending ? v : version(room().v),
    t = termsOf(current),
    allowed = ["Published", "Revision requested", "In progress"].includes(
      listing().state,
    );
  const approved = R.approvals.some((x) => x.u === S.me.id && x.v === v?.id);
  return (
    '<div class="card stack">' +
    row(tag(listing().state), tag(room().status), btn("myNotes", "Private notes", "lock")) +
    (pending && v.expires ? "<small>Proposal expires " + stamp(v.expires) + "</small>" : "") +
    "<h3>" +
    esc(t.title) +
    '</h3><b class="money">' +
    money(t) +
    " · " +
    esc(t.deadline) +
    "</b><details " +
    (pending ? "open" : "") +
    "><summary>" +
    (current ? "Version #" + current.id : "Original brief") +
    "</summary>" +
    termsView(t, listing().t) +
    "</details>" +
    (!allowed
      ? ""
      : row(
          pending && !approved
            ? btn(
                "decision:approve:" + v.id,
                "Approve #" + v.id,
                "check",
                "primary",
              )
            : "",
          pending
            ? btn(
                "decision:" +
                  (v.author === S.me.id ? "withdraw" : "reject") +
                  ":" +
                  v.id,
                v.author === S.me.id ? "Withdraw" : "Reject",
              )
            : "",
          v || !owner()
            ? btn(
                "offer",
                pending
                  ? "Counteroffer"
                  : room().v
                    ? "Request change"
                    : "New proposal",
                "file-pen",
                "active",
              )
            : "<small>Waiting for a contributor proposal</small>",
        )) +
    (current ? btn("previewTerms:" + current.id, "Preview agreement", "file-text", "active") : "") +
    historyView() +
    "</div>"
  );
}
views.Conversation = () =>
  '<div class="row between">' +
  btn("go:Messages", "Inbox", "arrow-left") +
  btn("member:" + other(room()), person(other(room())).name, "user") +
  btn("chat:archive", room().archived ? "Restore" : "Archive", "archive") +
  "</div>" + dealRoom() +
  (room().v ? workspace() : "");
function chat() {
  const peer = other(room()),
    read = R.receipts.find((x) => x.u === peer)?.last || 0,
    tail = R.messages.at(-1);
  if (room().unread && tail && document.visibilityState === "visible")
    act("read", { r: rid, id: tail.id }).catch((e) => toast(e.message));
  return (
    '<div class="card stack"><div class="row between">' +
    title("Discussion") +
    (R.more ? btn("earlier","Earlier messages") : "") +
    (person(peer).seen == null ? "" : tag(Date.now() / 1000 - person(peer).seen < 55 ? "Online" : "Offline")) +
    "</div>" + chatControls() +
    '<input id="find" type="search" placeholder="Search messages" aria-label="Search messages"><div class="chat">' +
    (R.messages
      .map((m) => {
        const mine = m.u === S.me.id;
        return (
          '<div class="bubble ' +
          (mine ? "mine" : "") +
          '">' +
          (m.pin ? tag("Pinned") : "") +
          (m.reply
            ? "<p>↳ " +
              esc(R.messages.find((y) => y.id === m.reply)?.body.slice(0, 70)) +
              "</p>"
            : "") +
          '<div class="copy">' +
          esc(m.body || "Message deleted") +
          "</div><small>" +
          stamp(m.created) +
          (m.edited ? " · edited" : "") +
          (mine ? (read >= m.id ? " · Read" : " · Sent") : "") +
          "</small>" +
          (m.body
            ? row(
                btn("chat:star:"+m.id, m.starred ? "Unstar" : "Star", "star"),
                ...[
                  "reply",
                  "react",
                  "pin",
                  ...(mine ? ["edit", "delete"] : []),
                ].map((n, i) =>
                  btn(
                    "chat:" + n + ":" + m.id,
                    n === "react"
                      ? String(R.reactions.filter((x) => x.m === m.id).length)
                      : "",
                    ["reply", "thumbs-up", "pin", "pencil", "trash-2"][i],
                  ),
                ),
              )
            : "") +
          "</div>"
        );
      })
      .join("") || empty("Discuss the scope and timeline here.")) +
    '</div><small id="typing"></small><form id="message">' +
    (reply ? btn("chat:reply:0", "Cancel reply #" + reply, "x") : "") +
    '<div class="row"><input class="grow" name="body" maxlength="4000" required placeholder="Write a message" aria-label="Message" value="' +
    esc(composerValue()) + '">' +
    submit(failedSends.get(conversationKey())?.body === composerValue() ? "Retry send" : "Send") +
    "</div></form><details><summary>Files & voice · " +
    R.files.length +
    "</summary>" +
    roomAttachments() +
    uploader("room", rid) +
    (navigator.mediaDevices && window.MediaRecorder
      ? btn("voice", "Record voice note", "mic")
      : "") +
    "</details></div>"
  );
}
let typed = 0,
  rec;
document.addEventListener("input", (e) => {
  if (e.target.id === "find")
    document
      .querySelectorAll(".bubble")
      .forEach(
        (b) =>
          (b.hidden = !b.textContent
            .toLowerCase()
            .includes(e.target.value.toLowerCase())),
      );
  if (
    page !== "Team" &&
    e.target.closest("#message") &&
    socket?.readyState === 1 &&
    Date.now() - typed > 1800
  ) {
    socket.send(String(rid));
    typed = Date.now();
  }
});
actions.voice = async () => {
  if (rec?.state === "recording") {
    rec.stop();
    return;
  }
  const r = rid,
    stream = await navigator.mediaDevices.getUserMedia({ audio: true }),
    chunks = [];
  const stop = () => stream.getTracks().forEach((t) => t.stop());
  try {
    const recorder = (rec = new MediaRecorder(stream));
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = async () => {
      stop();
      const d = new FormData();
      d.append(
        "file",
        new Blob(chunks),
        "voice." + (recorder.mimeType.includes("mp4") ? "mp4" : "webm"),
      );
      sheet.close();
      if (confirm("Share this recording?"))
        try {
          await api("file/room/" + r, d);
          await sync();
        } catch (e) {
          toast(e.message);
        }
    };
    recorder.start();
    modal(
      "Recording · up to 60 seconds",
      btn("voice", "Stop recording", "square", "primary"),
    );
    sheet.addEventListener(
      "close",
      () => {
        if (recorder.state === "recording") recorder.stop();
      },
      { once: true },
    );
    setTimeout(() => {
      if (recorder.state === "recording") recorder.stop();
    }, 60000);
  } catch (e) {
    stop();
    throw e;
  }
};
actions.chat = async (n, id) => {
  if (n === "reply") {
    reply = +id;
    render();
    $("#message input").focus();
    return;
  }
  let body;
  if (n === "edit") {
    body = prompt("Edit message", R.messages.find((x) => x.id === +id).body);
    if (!body) return;
  }
  if (n === "delete" && !(await ask("Delete this message?", "Delete message"))) return;
  await act(n, { r: rid, id: id ? +id : undefined, body });
  await sync();
};
forms.message = d => sendProjectMessage(d);
function historyView() {
  return (
    "<details><summary>Agreement history · " +
    R.versions.length +
    "</summary>" +
    [...R.versions]
      .reverse()
      .map(
        (v, i, arr) =>
          "<details><summary>#" +
          v.id +
          " · " +
          esc(v.status) +
          " · " +
          money(termsOf(v)) +
          "</summary><p>" +
          esc(person(v.author).name) +
          " · " +
          stamp(v.created) +
          "</p>" +
          R.approvals
            .filter((x) => x.v === v.id)
            .map(
              (x) =>
                "<p>Approved by " +
                esc(x.name) +
                " · " +
                stamp(x.stamp) +
                "</p>",
            )
            .join("") +
          (v.status === "Agreed"
            ? '<a href="/pdf/agreement/' + v.id + '" download>Agreement PDF</a>'
            : "") +
          termsView(termsOf(v), termsOf(arr[i + 1])) +
          "</details>",
      )
      .join("") +
    "</details>"
  );
}
function workspace() {
  const state = listing().state,
    active = ["In progress", "Revision requested"].includes(state),
    t = termsOf(version(room().v)),
    done = R.tasks.filter((x) => x.status === "Done").length;
  return (
    '<section class="card stack"><div class="row between">' +
    title("Workspace · " + state) +
    '<a class="btn" download href="/pdf/agreement/' +
    room().v +
    '">Agreement #' +
    room().v +
    " ↓</a></div><p>" +
    esc(t.deliverables) +
    " · Due " +
    esc(t.deadline) +
    "</p><p>Milestones · " +
    esc(t.milestones) +
    "</p>" +
    row(
      tag(done + " of " + R.tasks.length + " tasks complete"),
      ...(active
        ? owner()
          ? []
          : ["submit"]
        : state === "Submitted" && owner()
          ? ["revise", "complete"]
          : state === "Completed" && owner()
            ? ["close"]
            : []
      )
        .concat(active || state === "Submitted" ? ["dispute"] : [])
        .map((n) =>
          btn(
            "stage:" + n,
            {
              submit: "Submit delivery",
              revise: "Request revision",
              complete: "Approve delivery",
              close: "Close project",
              dispute: "Open dispute",
            }[n],
            "",
            "primary",
          ),
        ),
    ) +
    studioProgress(t.deadline, state) +
    (active
      ? '<form id="task"><div class="row"><input class="grow" name="body" placeholder="New task" required aria-label="Task">' +
        input("due", "Due date", "", "date") +
        taskOptions() + submit("Add task") +
        "</div></form>"
      : "") +
    studioBoard(active) +
    btn("calendar","Studio calendar","calendar","active") + fileHistory() +
    btn("go:Team:" + rid, "Team chat & members", "users", "active") +
    ledger() +
    reviewForm() +
    "<details><summary>Activity & submissions</summary>" +
    R.timeline
      .map((x) => "<p>" + stamp(x.created) + " · " + esc(x.body) + "</p>")
      .join("") +
    "</details></section>"
  );
}
const mutate = async (n, d = {}) => {
  await act(n, { ...d, r: rid });
  await sync();
};
forms.task = (d) => mutate("task", d);
actions.move = (id, status) => mutate("move", { id: +id, status });
actions.stage = (n) => {
  if (["submit", "revise", "dispute"].includes(n)) {
    const body = prompt(
      "Provide details and refer to any files shared in the discussion.",
    );
    if (body) return mutate(n, { body });
  } else if (confirm("Confirm this project status change?")) return mutate(n);
};
const demo =
  "<p>Simulation only · No money moves. Bank, UPI and card payments are offline.</p>";
function payments(list) {
  return (
    list
      .map((x) => {
        const a = S.rooms.find((y) => y.id === x.r),
          p = project(a.p),
          mine = p.owner === S.me.id;
        const next = mine
          ? { Requested: "pay", Paid: "refund" }[x.state]
          : x.state === "Refund requested"
            ? "return"
            : null;
        return (
          '<div class="card stack">' +
          row(
            tag(x.state),
            "<strong>" +
              esc(x.label) +
              " · " +
              money({ currency: x.currency, budget: x.amount }) +
              "</strong>",
          ) +
          "<small>" +
          esc(p.t.title) +
          " · " +
          stamp(x.created) +
          " · Fee " +
          x.fee +
          "</small>" +
          row(
            '<a download href="/pdf/invoice/' + x.id + '">Demo invoice</a>',
            next
              ? btn(
                  "pay:" + x.r + ":" + x.id + ":" + next,
                  {
                    pay: S.stripe
                      ? "Open Stripe test checkout"
                      : "Simulate payment",
                    refund: "Request refund",
                    return: "Approve demo refund",
                  }[next],
                  "",
                  "active",
                )
              : "",
          ) +
          "</div>"
        );
      })
      .join("") || empty("No transactions yet.")
  );
}
function ledger() {
  return (
    title("Milestone payments") +
    demo +
    (!owner() && !["Closed", "Disputed"].includes(listing().state)
      ? '<form id="request" class="two">' +
        input("label", "Milestone") +
        input("amount", "Amount", "", "number") +
        submit("Request demo payment") +
        "</form>"
      : "") +
    payments(S.payments.filter((x) => x.r === rid))
  );
}
forms.request = (d) => mutate("request", d);
actions.pay = async (r, id, n) => {
  if (n === "pay" && S.stripe) {
    location.assign((await api("checkout/" + id, {})).url);
    return;
  }
  if (confirm("Confirm simulated transaction?")) {
    await act(n, { r: +r, id: +id });
    await sync();
  }
};
function totals() {
  const sums = {};
  for (const x of S.payments) {
    const p = project(S.rooms.find((y) => y.id === x.r).p),
      c = x.currency,
      mine = p.owner === S.me.id;
    sums[c] ??= { earned: 0, spent: 0, pending: 0 };
    if (x.state === "Requested") sums[c].pending += x.amount;
    if (["Paid", "Refund requested"].includes(x.state))
      sums[c][mine ? "spent" : "earned"] += mine ? x.amount : x.amount - x.fee;
  }
  return Object.entries(sums)
    .map(([c, x]) =>
      row(
        tag(c + " earned " + x.earned),
        tag("Spent " + x.spent),
        tag("Pending " + x.pending),
      ),
    )
    .join("");
}
views.Payments = () =>
  title("Demo ledger") + demo + totals() + payments(S.payments);
function assistant() {
  return (
    "<details><summary>Campusly AI · " +
    (S.ai ? "Review before sending" : "Provider offline") +
    "</summary>" + btn("localAdvice","Local suggestions") +
    '<div id="localAdvice" class="copy" aria-live="polite"></div>' +
    "<p>Paste only information you have permission to share. Your text goes to the configured AI provider. Suggestions never change project terms or payments.</p>" +
    (S.ai
      ? '<form id="assist">' +
        input("goal", "Draft or analyze", "", [
          "Improve description",
          "Flag unclear requirements",
          "Estimate budget and timeline",
          "Recommend technology",
          "Write proposal",
          "Summarize conversation",
          "Compare offers",
          "Plan milestones and tasks",
          "Prepare dispute notes",
          "Flag suspicious activity",
          "Translate to English",
          "Translate to Hindi",
          "Translate to Marathi",
          "Recommend portfolio improvements",
        ]) +
        input("context", "Context", "", "area", true) +
        '<label><input type="checkbox" name="consent" required>I have consent to share this text.</label>' +
        submit("Generate suggestion") +
        '<div id="advice" class="copy"></div></form>'
      : "") +
    "</details>"
  );
}
forms.assist = async (d) => {
  $("#advice").textContent = "Drafting…";
  try {
    $("#assist [name=consent]").checked = false;
    $("#advice").textContent = (
      await api("suggest", { context: d.goal + "\n" + d.context, consent:d.consent==="on" })
    ).text;
  } finally {
    if ($("#advice")?.textContent === "Drafting…")
      $("#advice").textContent = "";
  }
};
actions.seen = async () => {
  await act("seen");
  await sync();
};
function reviewForm() {
  if (!["Completed", "Closed"].includes(listing().state)) return "";
  if (S.reviews.some((x) => x.r === rid && x.u === S.me.id))
    return tag("Review posted");
  return (
    '<details><summary>Review collaboration</summary><form id="review">' +
    [
      "Communication",
      "Technical quality",
      "Professionalism",
      "Deadline adherence",
      "Requirement clarity",
      "Payment reliability",
      "Overall experience",
    ]
      .map((k, i) => input("s" + i, k, "", ["", "1", "2", "3", "4", "5"]))
      .join("") +
    input("body", "Public feedback", "", "area", true) +
    submit("Post review") +
    "</form></details>"
  );
}
forms.review = (d) =>
  mutate("review", {
    body: d.body,
    scores: Array.from({ length: 7 }, (_, i) => d["s" + i]),
  });
views.Admin = () => {
  const a = S.admin;
  if (!a) return empty("Administrator access required.");
  return (
    title("Operations") +
    row(
      tag(a.users.length + " members"),
      tag(a.count + " projects"),
      tag(a.transactions.length + " ledger records"),
      tag("Database connected"),
    ) +
    '<form id="fee">' +
    input("fee", "Demo commission % · 0–30", a.commission) +
    submit("Save commission") +
    "</form>" +
    title("Reports & disputes") +
    (a.reports
      .map(
        (x) =>
          '<div class="card stack">' +
          esc(x.body) +
          row(
            tag(x.status),
            tag("From #" + x.u + " about #" + x.target),
            x.rental && x.status === "Open" ? btn("evidence:" + x.rental, "View condition photos") : "",
            x.status === "Open" ? btn("admin:resolve:" + x.id, "Resolve") : "",
          ) +
          "</div>",
      )
      .join("") || empty("No reports")) +
    title("Members") +
    a.users
      .map((x) =>
        row(
          esc(x.name) + " #" + x.id,
          btn("admin:badge:" + x.id, x.verified ? "Remove badge" : "Verify"),
          x.id !== S.me.id
            ? btn("admin:suspend:" + x.id, x.suspended ? "Restore" : "Suspend")
            : "",
        ),
      )
      .join("") +
    "<details><summary>Demo ledger</summary>" +
    a.transactions
      .map(
        (x) => "<p>#" + x.id + " · " + x.amount + " · " + esc(x.state) + "</p>",
      )
      .join("") +
    "</details><details><summary>Latest audit events</summary>" +
    a.audit
      .map(
        (x) =>
          "<p>" +
          stamp(x.created) +
          " · #" +
          x.u +
          " · " +
          esc(x.action) +
          " · " +
          esc(x.ref) +
          "</p>",
      )
      .join("") +
    "</details>"
  );
};
actions.admin = async (n, id) => {
  const body =
    n === "resolve"
      ? prompt("Explain the resolution")
      : confirm("Confirm account change?");
  if (body) {
    await act(n, { id: +id, body });
    await sync();
  }
};
forms.fee = async (d) => {
  if (!d.fee.trim()) return;
  await act("commission", { id: +d.fee });
  await sync();
  toast("Commission saved");
};
views.Team = () => {
  markChannel("team",rid,R.messages);
  const admin = R.creator === S.me.id,
    extra = R.members.filter((id) => ![R.creator, R.contributor].includes(id));
  return (
    btn("go:Workspace", "Workspaces", "arrow-left") +
    title(S.groups.find((x) => x.r === rid)?.title) +
    "<p>Team members see the group discussion, shared notes and meetings. Agreements, files, private messages and payments remain between the creator and contributor.</p>" +
    btn("openBoard","Open whiteboard","pencil","active") +
    meetingBoard() +
    sharedStudio() +
    roleBoard(true) +
    row(...R.members.map((id) => tag(person(id).name))) +
    (admin
      ? '<form id="addMember"><select name="id" aria-label="Add team member" required><option value="">Select a member</option>' +
        S.people
          .filter((x) => !R.members.includes(x.id))
          .map(
            (x) => '<option value="' + x.id + '">' + esc(x.name) + "</option>",
          )
          .join("") +
        "</select>" +
        submit("Add member") +
        "</form>"
      : "") +
    row(
      ...extra
        .filter((id) => admin || id === S.me.id)
        .map((id) =>
          btn(
            "removeMember:" + id,
            admin ? "Remove " + person(id).name : "Leave team",
          ),
        ),
    ) +
    '<div class="card stack"><div class="chat">' +
    olderChannel("team",rid,R.messages) +
    R.messages
      .map(
        (m) =>
          '<div class="bubble"><small>' +
          esc(person(m.u).name) +
          " · " +
          stamp(m.created) +
          '</small><div class="copy">' +
          esc(m.body) +
          "</div></div>",
      )
      .join("") +
    '</div><form id="message">' +
    input("body", "Team message", "", "text", true) +
    submit("Send") +
    "</form></div>"
  );
};
const directMessage = forms.message;
forms.message = async (d) => {
  if (page !== "Team") return directMessage(d);
  await channelSend("team",rid,d,payload=>api("team/" + rid + "/send", payload));
  await sync();
};
forms.addMember = async (d) => {
  if (await ask("Share the group chat history, notes and meetings with this member?", "Add member")) {
    await api("team/" + rid + "/add", d);
    await sync();
  }
};
actions.removeMember = async (id) => {
  await api("team/" + rid + "/remove", { id });
  await go("Workspace");
};
