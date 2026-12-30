const modules = {
  resume: "Continue where you left off",
  pending: "Offers and handoffs",
  deadlines: "Project deadlines",
  chats: "Active conversations",
  saved: "Saved searches",
  suggest: "Marketplace picks",
  projects: "Projects for you",
  opportunities: "Campus opportunities",
  posts: "Campus posts",
  people: "Suggested collaborators",
  recent: "Recently viewed",
  stats: "Project metrics",
  activity: "Recent activity",
  ledger: "Demo finances",
};

function interestsOf(profile) {
  return [...new Set([...termsIn(profile.skills || ""), ...termsIn(profile.interests || "")])];
}
function collaborators(interests) {
  if (!interests.length) return "";
  const eligible = new Set(S.collaborators.map(x => x.id));
  const matches = S.people.filter(p => eligible.has(p.id) && onCampus(p.id))
    .map(p => {
      const profile = JSON.parse(p.profile);
      const terms = interestsOf(profile);
      const common = interests.filter(x => terms.includes(x));
      return {p, profile, common};
    })
    .filter(x => x.common.length && !["Away", "Busy"].includes(x.profile.availability))
    .sort((a, b) => b.common.length - a.common.length).slice(0, 3);
  if (!matches.length) return "";
  return '<div class="grid">' + matches.map(({p, common}) =>
    '<article class="card stack"><h3>' + esc(p.name) + "</h3><p>In common · " +
    esc(common.slice(0, 3).join(", ")) + "</p>" +
    btn("member:" + p.id, "View profile", "user", "active") + "</article>"
  ).join("") + "</div>";
}
function homeBlocks() {
  const work = S.rooms.filter(x => x.v &&
    !["Completed", "Closed"].includes(project(x.p).state));
  const completed = S.rooms.filter(x => x.v).length - work.length;
  const reviews = S.reviews.filter(x => x.target === S.me.id).length;
  const pending = S.rooms.filter(x => x.status === "Pending");
  const chats = S.rooms.filter(x => !x.archived && x.status !== "Closed")
    .sort((a, b) => b.unread - a.unread);
  const orders = campus().deals.filter(o =>
    ["Offered", "Booked", "Reserved", "Returning", "Borrowed"].includes(o.stage));
  const recent = items().filter(x => x.viewed && !x.hidden)
    .sort((a, b) => b.viewed - a.viewed).slice(0, 3);
  const posted = S.projects.filter(p => p.owner === S.me.id && p.state !== "Draft");
  const suggested = items().filter(x => available(x) && !owned(x) && onCampus(x.owner));
  const interests = interestsOf(JSON.parse(S.me.profile));
  const reasons = new Map(suggested.map(x => {
    const text = [x.title, x.category, meta(x).skills].join(" ").toLowerCase();
    return [x.id, interests.filter(term => text.includes(term))];
  }));
  suggested.sort((a,b) => reasons.get(b.id).length - reasons.get(a.id).length);
  const picks = (kinds) => {
    const results = suggested.filter(x => kinds.includes(x.kind)).slice(0, 3);
    if (!results.length) return "";
    const matched = [...new Set(results.flatMap(x => reasons.get(x.id)))];
    return (matched.length ? "<small>Matches your profile · " +
      esc(matched.slice(0, 3).join(", ")) + "</small>" : "") + itemGrid(results);
  };
  const projects = openProjects().filter(p => p.owner !== S.me.id)
    .sort((a, b) => match(b) - match(a)).slice(0, 3);
  const searches = settings().searches || [];
  const recentLinks = recentPages();
  const metrics = [
    ["My projects", posted.length, "Projects posted", "folder"],
    ["Proposals", pending.length, "Pending offers", "file-text"],
    ["Workspace", work.length, "Active projects", "layers"],
    ["Messages", [...S.rooms,...S.groups,...campus().deals].reduce((n,x)=>n+x.unread,0), "Unread messages", "messages-square"],
  ];
  return {
    resume: recentLinks.length ? row(...recentLinks.map(n =>
      btn("go:" + n, channelName(n), nav[n], "active"))) : "",
    pending: orders.slice(0, 3).map(orderLink).join("") +
      pending.slice(0, 3).map(roomLink).join(""),
    chats: chats.filter(x => !pending.includes(x)).slice(0, 3).map(roomLink).join(""),
    deadlines: work.sort((a,b) => a.due.localeCompare(b.due)).slice(0, 4)
      .map(x => row(tag((x.due < today() ? "Overdue · " : "") + x.due), roomLink(x))).join(""),
    saved: searches.length ? row(...searches.slice(0, 5).map((s, i) =>
      btn("recall:" + i, s, "search"))) : "",
    suggest: picks(["Sale", "Rental", "Exchange", "Service"]),
    projects: projects.length ? cards(projects) : "",
    opportunities: picks(["Opportunity", "Team"]),
    posts: picks(["Post"]),
    people: collaborators(interests),
    recent: recent.length ? itemGrid(recent) : "",
    activity: S.events.slice(0, 4).map(e =>
      '<p class="line"><small>' + stamp(e.created) + "</small> " + esc(e.body) + "</p>").join(""),
    stats: completed || reviews || metrics.some(([, count]) => count) ? '<div class="grid stats">' +
      metrics.map(([n, v, l, i]) => '<button class="card between" data-act="go:' + n +
        '"><span class="metric">' + icon(i) + "</span><span>" + l +
        "</span><h2>" + v + "</h2></button>").join("") + "</div>" +
        row(tag(completed + " completed"), tag(reviews + " reviews"),
          tag(pending.filter(x => x.c !== S.me.id).length + " pending as creator")) : "",
    ledger: S.payments.length ? totals() : "",
  };
}

views.Home = () => {
  const blocks = homeBlocks(), layout = homeLayout();
  return '<section class="hero"><div class="stack"><h1>Hello, <em>' +
    esc(S.me.name.split(" ")[0]) +
    "</em></h1><p>What would you like to work on?</p>" +
    row(btn("go:Create", "Post a project", "plus", "primary"),
        btn("go:Explore", "Explore projects", "chevron-right", "link")) +
    "</div>" + art + "</section>" +
    '<div class="row between">' + title("Your campus") +
    btn("customize", "Customize", "sliders-horizontal", "link") +
    '</div><div class="choices">' + gates() + "</div>" +
    row(btn("go:Orders", "My offers & orders", "package", "active"),
        btn("savedItems", "Saved items", "heart"),
        btn("go:Opportunities", "Deadlines", "calendar")) +
    layout.order
      .filter(key => blocks[key] && !layout.hidden.includes(key))
      .map(key => '<section class="stack home-block" data-section="' + key + '">' +
        title(modules[key]) + (layout.pinned.includes(key) ? tag("Pinned") : "") + blocks[key] + "</section>").join("");
};

function homeLayout() {
  const saved = settings().layout || {
    order: [], pinned: [], hidden: optionsList.filter(k => !sections().includes(k))
  };
  const order = [...new Set([...saved.order, ...Object.keys(modules)])]
    .filter(key => Object.hasOwn(modules, key));
  order.sort((a,b) => Number(saved.pinned.includes(b)) - Number(saved.pinned.includes(a)));
  return {order, pinned: [...saved.pinned], hidden: [...saved.hidden]};
}
let draftLayout;
actions.customize = () => {
  draftLayout = homeLayout();
  modal("Customize home", '<p>Drag a section or move it with the arrows. Pinned sections come first. Empty sections stay hidden.</p>' +
    densityControl() + '<form id="preferences"><div id="organize"></div>' +
    row(btn("defaults", "Restore defaults"), submit("Save preferences")) + '</form>');
  drawLayout();
};
function drawLayout(focusKey, op) {
  const {order, pinned, hidden} = draftLayout;
  const control = (key, name, symbol, label) =>
    '<button type="button" class="plain" data-act="layout:' + key + ':' + name +
    '" aria-label="' + esc(label + " " + modules[key]) + '" title="' + label +
    '">' + icon(symbol) + '</button>';
  const list = $("#organize");
  list.innerHTML = order.map(key => {
    const pin = pinned.includes(key), hide = hidden.includes(key);
    return '<div draggable="true" data-block="' + key + '" class="arrange">' +
      '<span>' + esc(modules[key]) + (pin ? " · Pinned" : hide ? " · Hidden" : "") + '</span>' +
      control(key, "up", "arrow-up", "Move up") +
      control(key, "down", "arrow-down", "Move down") +
      control(key, "pin", pin ? "pin-off" : "pin", pin ? "Unpin" : "Pin") +
      control(key, "hide", hide ? "eye-off" : "eye", hide ? "Show" : "Hide") + '</div>';
  }).join("");
  icons();
  if (focusKey) list.querySelector('[data-act="layout:' + focusKey + ':' + op + '"]').focus();
  list.ondragstart = (e) => e.dataTransfer.setData("text/plain", e.target.closest("[data-block]").dataset.block);
  list.ondragover = (e) => e.preventDefault();
  list.ondrop = (e) => {
    e.preventDefault();
    const key = e.dataTransfer.getData("text/plain");
    const target = e.target.closest("[data-block]")?.dataset.block;
    if (order.includes(key) && order.includes(target)) moveBlock(key, order.indexOf(target), "up");
  };
}
function moveBlock(key, pos, op) {
  const {order, pinned} = draftLayout;
  if (!order[pos] || pinned.includes(key) !== pinned.includes(order[pos])) {
    toast("Move within the same group or change the pin first.");
    return;
  }
  order.splice(order.indexOf(key), 1);
  order.splice(pos, 0, key);
  drawLayout(key, op);
}
actions.layout = (key, op) => {
  const {order, pinned, hidden} = draftLayout;
  if (op === "up" || op === "down")
    return moveBlock(key, order.indexOf(key) + (op === "up" ? -1 : 1), op);
  const field = op === "pin" ? "pinned" : "hidden";
  const enable = !draftLayout[field].includes(key);
  draftLayout.pinned = pinned.filter(x => x !== key);
  draftLayout.hidden = hidden.filter(x => x !== key);
  if (enable) draftLayout[field].push(key);
  const rank = x => Number(draftLayout.pinned.includes(x));
  order.sort((a,b) => rank(b) - rank(a));
  drawLayout(key, op);
};
actions.defaults = () => {
  draftLayout = {order: Object.keys(modules), pinned: [], hidden: []};
  drawLayout();
};
forms.preferences = async () => {
  await action("layout", draftLayout);
  sheet.close();
  await sync();
};
