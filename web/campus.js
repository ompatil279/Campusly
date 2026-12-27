// The public front door never reads the signed-in state endpoint.
let afterLogin = "Home",
  searchText = "",
  section = "All";
const channels = {
  Market: "shopping-bag",
  Projects: "folders",
  Services: "briefcase-business",
  Opportunities: "calendar-days",
  Community: "messages-square",
  People: "users-round",
};
const sampleCategories = [
  "Books",
  "Electronics",
  "Calculators",
  "Web development",
  "Design",
  "Photography",
  "Internships",
  "Study groups",
];
const campusSearch = () =>
  '<form id="universal" class="universal">' +
  icon("search") +
  '<input aria-label="Search Campusly" type="search" name="query" maxlength="90" list="suggestions" value="' +
  esc(searchText) +
  '" placeholder="Search books, projects, skills…"><datalist id="suggestions">' +
  [
    ...new Set([
      ...sampleCategories,
      ...(S?.campus?.items || []).map((x) => x.title),
      ...(S?.projects || []).map((p) => p.t.title),
    ]),
  ]
    .slice(0, 70)
    .map((x) => '<option value="' + esc(x) + '"></option>')
    .join("") +
  "</datalist>" +
  btn("searchNow", "", "arrow-right", "primary") +
  "</form>";
actions.searchNow = () =>
  forms.universal({ query: $("#universal input").value });
forms.universal = ({ query }) => {
  searchText = query.trim();
  section = "All";
  return enter("Search");
};
function enter(n) {
  if (!S) {
    afterLogin = n;
    actions.mode("register");
    return;
  }
  return go(n);
}
actions.enter = enter;
actions.front = () => {
  mode = "welcome";
  afterLogin = "Home";
  searchText = "";
  render();
  scrollTo(0, 0);
};
const gates = () =>
  Object.entries(channels)
    .map(([n, i]) => btn("enter:" + n, n === "Market" ? "Marketplace" : n, i))
    .join("");
actions.frontMenu = () =>
  modal(
    "Explore Campusly",
    '<div class="stack">' + gates() + themeControl() + btn("mode:login", "Log in") + "</div>",
  );
const topics = {
  Market: ["Books", "Electronics", "Calculator under ₹700"],
  Projects: ["Web development", "Research", "Robotics"],
  Services: ["Illustration", "Photography", "Tutoring"],
  Opportunities: ["Internship", "Workshop", "Hackathon"],
  Community: ["Study group", "Lost", "Group buy"],
  People: ["Flutter", "Python", "Design"],
};
const channelName = (key) => key === "Market" ? "Marketplace" : key;
const categoryCards = () => Object.entries(channels)
  .map(([key, symbol]) => btn("topics:" + key, channelName(key), symbol))
  .join("");
actions.topics = (key) => {
  modal(channelName(key),
    '<div class="stack"><p>Search across Campusly or browse the full section after signing in.</p>' +
    row(...topics[key].map((term, i) => btn("topic:" + key + ":" + i, term, "search", "active"))) +
    btn("enter:" + key, "Browse " + channelName(key), "arrow-right", "primary") +
    "</div>");
};
actions.topic = (key, i) => forms.universal({query: topics[key][i]});

const ideas = ["Calculator under ₹700", "Flutter developer", "Camera rental", "Hackathon teammate"];
let ideaIndex = 0;
function suggestSearch() {
  const input = $(".landing #universal input");
  if (!input || document.hidden || input.value || input === document.activeElement ||
      matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  input.placeholder = ideas[ideaIndex++ % ideas.length];
}
setInterval(suggestSearch, 5000);

let publicTitles = {};
function publicControl(kind, id) {
  const shared = S.previews.some((entry) => entry[kind] === id);
  return btn("shareTitle:" + kind + ":" + id + ":" + (shared ? "off" : "on"),
    shared ? "Remove public title" : "Show title on homepage", "globe");
}
actions.shareTitle = async (kind, key, mode) => {
  const id = Number(key);
  const isProject = kind === "project";
  const title = isProject ? project(id).t.title : listingById(id).title;
  if (mode === "on" && !(await ask(
    "Anyone on the internet may see “" + title + "”. Check that it has no private details.",
    "Share title"))) return;
  await act("preview", {kind, id, title, public: mode === "on"});
  await sync();
  if (isProject) await actions.details(id);
  else await actions.item(id);
};
const collections = [
  ["Sale", "Popular products", "Market", "shopping-bag"],
  ["Project", "Recent projects", "Projects", "folders"],
  ["Service", "Student services", "Services", "briefcase-business"],
  ["Opportunity", "Campus opportunities", "Opportunities", "calendar-days"],
  ["Team", "Find a team", "Community", "users"],
];
actions.publicSearch = (kind, index) => forms.universal({query: publicTitles[kind][index]});
function showcase() {
  const visible = collections.filter(([kind]) => publicTitles[kind]?.length);
  if (!visible.length) return "";
  return '<section class="showcase"><h2>On campus</h2><p>Students chose to share these titles. Sign in for details.</p><div class="grid">' +
    visible.map(([kind, heading, page, symbol]) =>
      '<article class="card stack"><h3>' + heading + '</h3>' +
      publicTitles[kind].map((text, index) =>
        btn("publicSearch:" + kind + ":" + index, text, symbol, "plain")
      ).join("") + btn("enter:" + page, "Browse all", "arrow-right", "link") +
      "</article>"
    ).join("") + "</div></section>";
}
function landing() {
  return (
    '<header class="public"><div class="bar">' +
    brand +
    "<nav>" +
    gates() +
    '</nav><div class="tools">' +
    themeControl() +
    btn("mode:login", "Log in") +
    btn("mode:register", "Get started", "", "primary") +
    btn("frontMenu", "", "menu") +
    "</div></div></header>" +
    '<main id="main" tabindex="-1" class="landing"><section class="intro"><div class="pitch"><h1>Everything your <em>campus needs.</em></h1><p>Discover products, earn through your skills, find teammates and build something remarkable.</p>' +
    campusSearch() +
    row(
      btn("enter:Market", "Explore Campusly", "compass", "primary"),
      btn("enter:Sell", "Start Selling", "shopping-bag", "outline"),
      btn("enter:Create", "Post a Project", "plus", "link"),
    ) +
    '</div><div class="scene" aria-hidden="true"><div class="halo"></div>' +
    '<img src="/study.webp" srcset="/study-small.webp 420w, /study.webp 840w" sizes="(max-width: 800px) 360px, 500px" decoding="async" width="840" height="840" class="study" alt="" fetchpriority="high">' +
    [
      ["one", "file-text", "Project proposal", "Campus map · ₹1,200"],
      ["two", "message-circle", "Message", "Meet at the library?"],
      ["three", "pen-tool", "Portfolio", "UI design · Illustration"],
    ].map(([style, symbol, label, text]) =>
      '<div class="float ' + style + '">' + icon(symbol) +
      '<div><small>' + label + '</small><b>' + text + '</b></div></div>'
    ).join("") +
    '<small class="illustration">Illustrative preview</small></div></section>' +
    '<section class="launch"><h2>Explore <span>Campusly</span></h2><div class="choices">' +
    categoryCards() +
    "</div></section>" +
    showcase() +
    '<section class="steps"><h2>How it works</h2><div class="board">' +
    [
      [
        "01",
        "Find what you need",
        "Browse listings, post a request or find someone with the right skills.",
      ],
      [
        "02",
        "Agree on the details",
        "Discuss scope, price and dates privately before you commit.",
      ],
      [
        "03",
        "Finish together",
        "Confirm a campus handoff or share your work and review the delivery.",
      ],
    ]
      .map(
        ([i, h, p]) =>
          '<div class="card stack">' +
          tag(i) +
          title(h) +
          "<p>" +
          p +
          "</p></div>",
      )
      .join("") +
    "</div></section>" +
    '<section class="safe"><h2>Meet safely on campus</h2><p>Keep negotiations in Campusly. Meet in a public place and check the item before confirming a handoff.</p></section>' +
    '<section class="stack faq"><h2>Before you join</h2>' +
    [
      [
        "Who can see my details?",
        "Member profiles are visible to signed-in users. Keep sensitive information out of listings and meet in a public campus location.",
      ],
      [
        "What academic help is welcome?",
        "Ask for tutoring, feedback or collaboration allowed by your course. Never outsource graded work. Report prohibited requests to the moderation team.",
      ],
      [
        "Does Campusly process payments?",
        "This build records demo transactions only. Never send deposits, passwords or verification codes.",
      ],
    ]
      .map(
        ([q, a]) =>
          "<details><summary>" + q + "</summary><p>" + a + "</p></details>",
      )
      .join("") +
    '</section><section class="card row between"><h2>Ready to get started?</h2>' +
    btn("mode:register", "Join Campusly", "arrow-right", "primary") +
    '</section><footer class="row between">' +
    brand +
    densityControl() +
    btn("mode:register", "Create account", "arrow-right", "link") +
    "</footer></main>"
  );
}
function animateHero() {
  const intro = $(".intro");
  const scene = intro.querySelector(".scene");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let frame = 0;
  const reset = () => {
    cancelAnimationFrame(frame);
    frame = 0;
    scene.style.removeProperty("transform");
  };
  intro.addEventListener("pointerleave", reset);
  intro.addEventListener("pointercancel", reset);
  intro.addEventListener("pointermove", (event) => {
    if (reduced.matches || event.pointerType !== "mouse") return reset();
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      if (!intro.isConnected || reduced.matches) return;
      const rect = intro.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      scene.style.transform = `perspective(950px) rotateY(${x * 9}deg) rotateX(${-y * 6}deg)`;
    });
  });
}

if ("serviceWorker" in navigator && window.isSecureContext) {
  navigator.serviceWorker.register("/sw.js").catch(() => {
    console.warn("Campusly offline page unavailable");
  });
}
