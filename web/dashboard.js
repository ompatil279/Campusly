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
  recent: "Recently viewed",
  stats: "Project metrics",
  activity: "Recent activity",
  ledger: "Demo finances",
};

function homeBlocks() {
  const work = S.rooms.filter(x => x.v &&
    !["Completed", "Closed"].includes(project(x.p).state));
  const completed = S.rooms.filter(x => x.v).length - work.length;
  const reviews = S.reviews.filter(x => x.target === S.me.id).length;
  const pending = S.rooms.filter(x => x.status === "Pending");
  const chats = S.rooms.filter(x => !x.archived && x.status !== "Closed")
    .sort((a, b) => b.unread - a.unread);
  const orders = campus().deals.filter(o =>
    ["Offered", "Reserved", "Returning", "Borrowed"].includes(o.stage));
  const recent = items().filter(x => x.viewed && !x.hidden)
    .sort((a, b) => b.viewed - a.viewed).slice(0, 3);
  const posted = S.projects.filter(p => p.owner === S.me.id && p.state !== "Draft");
  const suggested = items().filter(x => available(x) && !owned(x) && onCampus(x.owner));
  const picks = (kinds) => {
    const results = suggested.filter(x => kinds.includes(x.kind)).slice(0, 3);
    return results.length ? itemGrid(results) : "";
  };
  const projects = openProjects().filter(p => p.owner !== S.me.id)
    .sort((a, b) => match(b) - match(a)).slice(0, 3);
  const searches = settings().searches || [];
  const recentLinks = recentPages();
  const metrics = [
    ["My projects", posted.length, "Projects posted", "folder"],
    ["Proposals", pending.length, "Pending offers", "file-text"],
    ["Workspace", work.length, "Active projects", "layers"],
    ["Messages", S.rooms.reduce((n, x) => n + x.unread, 0), "Unread messages", "messages-square"],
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
  const blocks = homeBlocks();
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
    Object.keys(modules)
      .filter(key => blocks[key] && (!optionsList.includes(key) || sections().includes(key)))
      .map(key => '<section class="stack home-block" data-section="' + key + '">' +
        title(modules[key]) + blocks[key] + "</section>").join("");
};
