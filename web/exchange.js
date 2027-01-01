// Authenticated exchange. All private operations are authorized on the server.
const typesOfPost = {
  Sale: ["Sell an item", "shopping-bag"],
  Wanted: ["Request an item", "search"],
  Rental: ["Rent an item", "calendar-days"],
  Exchange: ["Exchange items", "repeat"],
  Service: ["Offer a service", "briefcase-business"],
  "Skill swap": ["Swap skills", "handshake"],
  Opportunity: ["Post an opportunity", "calendar-plus"],
  Team: ["Find a teammate", "users"],
  Post: ["Community post", "messages-square"],
  Lost: ["Report lost item", "map-pin"],
  Found: ["Report found item", "map-pin"],
  "Group buy": ["Group buy", "shopping-cart"],
};
const feeds = {
  Market: [
    "Sale",
    "Wanted",
    "Rental",
    "Exchange",
    "Group buy",
    "Lost",
    "Found",
  ],
  Services: ["Service", "Skill swap"],
  Opportunities: ["Opportunity"],
  Community: ["Post", "Team", "Lost", "Found", "Group buy"],
};
const categories = [
  "Books",
  "Electronics",
  "Laptops",
  "Engineering equipment",
  "Calculators",
  "Lab instruments",
  "Hostel essentials",
  "Furniture",
  "Sports",
  "Fashion",
  "Bicycles",
  "Event accessories",
  "Other",
];
const campus = () => S.campus,
  items = () => campus().items,
  listingById = (id) => items().find((x) => x.id === +id),
  orderById = (id) => campus().deals.find((x) => x.id === +id);
const action = (name, d) => api("campus/" + name, d),
  meta = (x) => JSON.parse(x.details),
  photos = (x) => (x.photos ? x.photos.split(",") : []),
  available = (x) => !x.hidden && x.state === "Open" && x.expires >= today(),
  owned = (x) => x.owner === S.me.id;
const inr = (n) => "₹" + Number(n).toLocaleString("en-IN"),
  priceText = (x) =>
    x.price ? (x.auction ? "Auction · " : x.flash_end ? "Deal · " : "") + inr(x.price) + (x.kind === "Rental" ? " / day" : "") : "";
const info = (obj) =>
  Object.entries(obj)
    .filter(([, v]) => v)
    .map(
      ([k, v]) =>
        '<div class="row between line"><small>' +
        esc(k) +
        "</small><b>" +
        esc(v) +
        "</b></div>",
    )
    .join("");
let comparing = [], compareMember = null,
  take = 12,
  sortMode = "Newest";
const createGroups = [
  ["Marketplace", ["Sale", "Wanted", "Rental", "Exchange", "Group buy"]],
  ["Work together", ["Project", "Service", "Team", "Skill swap"]],
  ["Campus life", ["Opportunity", "Post", "Lost", "Found"]],
];
actions.compose = () => {
  const groups = createGroups.map(([heading, kinds]) => {
    const controls = kinds.map((kind) => {
      if (kind === "Project") return btn("go:Create", "Post a project", "folder-plus");
      const [label, icon] = typesOfPost[kind];
      return btn("newItem:" + kind, label, icon);
    });
    return "<section><h3>" + heading + '</h3><div class="chooser">' +
      controls.join("") + "</div></section>";
  });
  modal("Create", '<div class="stack creation">' + groups.join("") + "</div>");
};
actions.newItem = (k) => {
  const paid = ["Sale", "Service", "Rental", "Group buy", "Wanted"].includes(k);
  const cat =
    k === "Opportunity"
      ? [
          "Hackathon",
          "Internship",
          "Workshop",
          "Research",
          "Scholarship",
          "Campus event",
          "Volunteering",
          "Jobs",
          "Club recruitment",
          "Other",
        ]
      : ["Team", "Post", "Skill swap", "Service"].includes(k)
        ? [
            "Programming",
            "Design",
            "Photography",
            "Robotics",
            "Finance",
            "AI",
            "Mentoring",
            "Research",
            "Clubs",
            "Other",
          ]
        : categories;
  const needed = (key, label, type = "text") =>
    input(key, label, "", type, true);
  modal(
    typesOfPost[k][0],
    '<form id="publishItem" data-kind="' +
      k +
      '">' +
      needed("title", "Title") +
      needed("description", "Description", "area") +
      '<div class="two">' +
      input("category", "Category", "", cat) +
      needed("expires", "Available until", "date") +
      (paid
        ? needed(
            "price",
            {
              Sale: "Selling price",
              Rental: "Daily price",
              Wanted: "Maximum budget",
              Service: "Basic price",
              "Group buy": "Unit price",
            }[k] + " · INR" || "Price",
            "number",
          ) +
          input(
            "pricing",
            "Pricing",
            "",
            k === "Service" ? ["Package"] : ["Negotiable", "Fixed"],
          )
        : "") +
      (["Sale", "Rental", "Exchange"].includes(k)
        ? input("condition", "Condition", "", [
            "New",
            "Like new",
            "Good",
            "Fair",
            "Needs repair",
          ]) + input("original", "Original price · INR", "", "number")
        : "") +
      (k === "Rental" ? input("hourly", "Optional fixed hourly rate · INR", "", "number") : "") +
      (k === "Opportunity"
        ? needed("organizer", "Organizer") +
          input("event_date", "Event date · optional", "", "date") +
          input("eligibility", "Eligibility") +
          input("terms", "Stipend and terms") +
          input("link", "Registration link", "", "url")
        : "") +
      (k === "Group buy"
        ? needed("target", "Quantity target", "number") +
          input("minimum","Minimum units","","number")+input("tiers","Discounts · quantity:price per line","","area")
        : "") +
      input("location", "Public meeting spot") +
      input("skills", "Skills or keywords") +
      input("urgent", "Priority", "", ["Normal", "Urgent"]) +
      "</div>" +
      (k==="Wanted" ? input("request_kind","Looking for","",["Buy or rent","Rental only"])+
        input("identity","Public identity","",["Show my name","Hide my name"])+
        "<small>Hidden requests use matches only. Omit identifying details and photos. Moderators can see the author. Contacting a match reveals your profile.</small>":"")+
      (k === "Post" ? input("poll", "Poll · one choice per line, up to six", "", "area") : "") +
      (k === "Service" ? serviceEditor() : "") +
      (k === "Sale" ? '<details><summary>Run an auction</summary>' +
        '<p>Use the selling price as your starting bid. List one item. Leave all three fields blank for a regular sale.</p>' +
        input("auction_minutes", "Minutes from publication · up to 10,080", "", "number") +
        input("increment", "Minimum increase · INR", "", "number") +
        input("reserve", "Public reserve · defaults to starting bid", "", "number") +
        '</details><details><summary>Sell a bundle</summary>' +
        '<p>List two to ten items together. Enter one per line, for example Notebook | 120. Set the selling price below their combined value.</p>' +
        input("bundle", "Item name | separate price in INR", "", "area") + "</details>" : "") +
      '<label>Up to five photos · 5 MB each<input type="file" name="images" accept="image/png,image/jpeg,image/webp" multiple></label><small>Visible to members. Keep private details out of listings. Only offer permitted academic help.</small>' +
      listingHelp() +
      submit("Publish listing") +
      "</form>",
  );
  $("#publishItem [name=expires]").min = today();
};
async function uploadPicture(i, file) {
  const data = new FormData();
  data.append("file", file);
  await api("file/listing/photo/" + i, data);
}
forms.publishItem = async ({ images, ...d }, f) => {
  const files = Array.from(f.elements.images.files);
  if (files.length > 5 || files.some((x) => x.size > 5000000))
    throw Error("Choose up to five images under 5 MB.");
  const { id } = await action("post", { ...d, kind: f.dataset.kind });
  let issue;
  try {
    for (const file of files) await uploadPicture(id, file);
  } catch (e) {
    issue = e.message;
  }
  await go("Market");
  section = "Mine";
  render();
  await actions.item(id);
  if (issue) toast("Published. Photo upload stopped. " + issue);
};
forms.picture = async (d, f) => {
  await uploadPicture(f.dataset.id, d.picture);
  await sync();
  await actions.item(f.dataset.id);
};
const categoryIcons = new Map([
  ["Books", "book-open"], ["Cameras", "camera"], ["Laptops", "laptop"],
  ["Electronics", "headphones"], ["Engineering equipment", "wrench"],
  ["Calculators", "calculator"], ["Lab instruments", "microscope"],
  ["Hostel essentials", "lamp"], ["Furniture", "armchair"], ["Sports", "trophy"],
  ["Fashion", "shirt"], ["Bicycles", "bike"], ["Event accessories", "ticket"],
]);
const listingIcon = x => icon(categoryIcons.get(x.category) || typesOfPost[x.kind][1]);

function itemGrid(arr) {
  if (!arr.length)
    return empty("No matching listings. Clear the filters or post a request.");
  return (
    '<div class="grid listings shop">' +
    arr
      .slice(0, take)
      .map((x) => {
        const m = meta(x),
          pic = photos(x)[0];
        return (
          '<article class="card stack"><button class="photo" data-act="quickLook:' +
          x.id +
          '" aria-label="Open ' +
          esc(x.title) +
          '">' +
          (pic
            ? '<img loading="lazy" src="/picture/' + pic + '" alt="">'
            : listingIcon(x)) +
          (pic ? '<span class="count">' + icon("images") + photos(x).length + '</span>' : "") +
          '</button><div class="stack pad"><div class="row between">' +
          row(
            tag(m.bundle ? m.bundle.length + " item bundle" : x.kind),
            x.checked
              ? tag("Verified")
              : x.kind === "Opportunity"
                ? tag("Community submitted")
                : "",
            m.urgent === "Urgent" ? tag("Urgent") : "",
            available(x)
              ? ""
              : tag(
                  x.hidden
                    ? "Hidden"
                    : x.state === "Open"
                      ? "Expired"
                      : x.state,
                ),
          ) +
          btn("saveItem:" + x.id, "", "heart", x.saved ? "active" : "plain") +
          "</div><h3>" +
          esc(x.title) +
          "</h3><small>" +
          esc(
            [
              m.condition,
              x.category,
              x.owner ? person(x.owner).name : "Private requester",
              x.rating ? x.rating + "/5" : "",
            ]
              .filter(Boolean)
              .join(" · "),
          ) +
          '</small><div class="row between"><b class="money">' +
          priceText(x) +
          "</b>" +
          btn("item:" + x.id, "Details", "arrow-up-right", "active") +
          "</div>" +
          (page === "Market" || page === "Products" ?
            '<button type="button" class="compare-pick" data-act="chooseListing:' + x.id +
            '" aria-pressed="' + comparing.includes(x.id) + '" aria-label="Compare ' + esc(x.title) + '">' +
            icon(comparing.includes(x.id) ? "check" : "columns-2") +
            (comparing.includes(x.id) ? "Selected" : "Compare") + "</button>" : "") +
          "</div></article>"
        );
      })
      .join("") +
    "</div>" +
    (arr.length > take ? btn("moreItems", "Show more") : "")
  );
}
actions.moreItems = () => {
  take += 12;
  render();
};
actions.saveItem = async (id) => {
  await action("save", { id: +id });
  await sync();
  if (sheet.open) await actions.item(id);
};
const termsIn = (s) =>
  s
    .toLowerCase()
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
function people(words = []) {
  const skills = termsIn(JSON.parse(S.me.profile).skills || "");
  const data = S.people
    .filter(
      (p) =>
        p.id !== S.me.id && onCampus(p.id) &&
        words.every((w) =>
          (p.name + " " + p.profile).toLowerCase().includes(w),
        ),
    )
    .map((p) => {
      const f = JSON.parse(p.profile),
        common = skills.filter((x) => termsIn(f.skills || "").includes(x));
      return { p, f, common };
    })
    .sort((a, b) => b.common.length - a.common.length);
  return data.length
    ? '<div class="grid listings">' +
        data
          .map(
            ({ p, f, common }) =>
              '<article class="card stack">' +
              row(title(p.name), tag(f.availability || "Member")) +
              "<p>" +
              esc(f.headline || f.college || f.skills) +
              "</p>" +
              (common.length
                ? tag("Shared skills · " + common.join(", "))
                : "") +
              row(
                btn("member:" + p.id, "Profile", "user", "active"),
                btn(
                  "follow:" + p.id,
                  campus().following.includes(p.id) ? "Unfollow" : "Follow",
                  "user-plus",
                ),
              ) +
              "</article>",
          )
          .join("") +
        "</div>"
    : empty("No matching members yet.");
}
actions.follow = async (id) => {
  await action("follow", { id: +id });
  await sync();
};
views.People = () => title("Discover people") + people();
views.Projects = views.Explore;
const optionsList = ["stats", "suggest", "recent", "activity"];
const settings = () => campus().settings,
  sections = () => settings().sections || optionsList;
actions.remember = async () => {
  const arr = settings().searches || [];
  await action("settings", {
    ...Object.fromEntries(sections().map((k) => [k, true])),
    searches: arr.includes(searchText)
      ? arr.filter((x) => x !== searchText)
      : [searchText, ...arr].slice(0, 20),
  });
  await sync();
};
actions.recall = (i) => forms.universal({ query: settings().searches[i] });
actions.filterItems = (k) => {
  section = k;
  take = 12;
  render();
};
actions.sortItems = (k) => {
  sortMode = k;
  render();
};
actions.clearItems = () => {
  priceScope = "";
  searchText = "";
  section = "All";
  take = 12;
  render();
};
function discover(n) {
  const searches = settings().searches || [],
    global = n === "Search";
  const query = searchText.toLowerCase(),
    cut = query.match(/(below|above|under|over|<|>)\s*₹?\s*([\d,]+)/),
    words = query
      .replace(cut?.[0] || "", "")
      .split(/\s+/)
      .filter(
        (w) =>
          ![
            "",
            "find",
            "me",
            "a",
            "an",
            "show",
            "someone",
            "who",
            "knows",
            "and",
            "for",
            "paying",
          ].includes(w),
      );
  const match = (s, price) =>
    words.every((w) => s.toLowerCase().includes(w)) &&
    (!cut ||
      (/under|below|</.test(cut[1])
        ? +price < +cut[2].replaceAll(",", "")
        : +price > +cut[2].replaceAll(",", "")));
  const arr = items().filter(
    (x) =>
      (section === "Mine" || onCampus(x.owner)) &&
      (global ||
        feeds[n].includes(x.kind) ||
        ["Mine", "Saved", "Recent", "Applied"].includes(section)) &&
      (section === "Mine"
        ? owned(x)
        : section === "Saved"
          ? x.saved
          : section === "Recent"
            ? x.viewed
            : section === "Applied"
              ? x.mine?.includes("applied")
              : available(x) && (section === "All" || section === x.kind)) &&
      match(
        [x.title, x.description, x.category, x.kind, x.details].join(" "),
        x.price,
      ),
  );
  if (section === "Recent") arr.sort((a, b) => b.viewed - a.viewed);
  else if (sortMode === "Low price") arr.sort((a, b) => a.price - b.price);
  else if (sortMode === "Deadline")
    arr.sort((a, b) => a.expires.localeCompare(b.expires));
  else if (sortMode === "Popular")
    arr.sort((a, b) => b.likes + b.joined - a.likes - a.joined);
  const explorer = n === "Market" ? priceExplorer(arr) : null;
  const projects = openProjects().filter((p) =>
    match("projects " + p.terms, p.t.budget),
  );
  return (
    '<div class="row between">' +
    title(n === "Market" ? "Marketplace" : global ? "Search Campusly" : n) +
    btn("compose", "Create", "plus", "primary") +
    "</div>" +
    (explorer?.html || "") +
    row(
      n === "Community" ? btn("radar","Campus Radar","radar","active") : "",
      n === "Community" ? btn("clubs","Clubs","users") : "",
      n === "Market" ? btn("advanced", "Product filters", "sliders-horizontal", "active") : "",
      n === "Market" ? btn("budgetPlan", "Plan a budget", "calculator", "active") : "",
      btn("clearItems", "Clear", "rotate-ccw"),
      searchText
        ? btn(
            "remember",
            searches.includes(searchText) ? "Remove search" : "Save search",
            "bookmark",
          )
        : "",
      ...searches.map((s, i) => btn("recall:" + i, s, "search", "active")),
    ) +
    '<div class="row filters">' +
    ["All", ...(feeds[n] || []), "Saved", "Mine", "Recent", "Applied"]
      .map((s) =>
        btn("filterItems:" + s, s, "", s === section ? "primary" : "plain"),
      )
      .join("") +
    "</div>" +
    row(
      ...["Newest", "Low price", "Deadline", "Popular"].map((s) =>
        btn("sortItems:" + s, s, "", s === sortMode ? "active" : "plain"),
      ),
    ) +
    compareTray() +
    (arr.length || !global ? itemGrid(explorer?.results || arr) : "") +
    (global && section === "All"
      ? (projects.length ? title("Projects") + cards(projects) : "") +
        title("People") +
        people(words)
      : "")
  );
}
for (const name of [...Object.keys(feeds), "Search"])
  views[name] = () => discover(name);
function compareChoices() {
  if (compareMember !== S.me.id) {
    comparing = [];
    compareMember = S.me.id;
  }
  const entries = comparing.map(listingById).filter(Boolean);
  comparing = entries.map(x => x.id);
  return entries;
}

function compareTray() {
  const choices = compareChoices();
  if (!choices.length) return "";
  return '<section class="compare-tray" aria-label="Selected listings">' +
    '<div><small>YOUR SHORTLIST</small><strong>' + choices.length + ' of 3 selected</strong></div>' +
    '<div class="row">' + choices.map(x =>
      btn("chooseListing:" + x.id, x.title, "x")).join("") + '</div>' +
    btn("compare", "Compare (" + choices.length + ")", "columns-2", "primary") + '</section>';
}

function toggleComparison(id) {
  compareChoices();
  if (comparing.includes(id)) comparing = comparing.filter(key => key !== id);
  else if (comparing.length >= 3) {
    toast("Remove a listing before adding another.");
    return false;
  } else if (listingById(id)) comparing.push(id);
  else return false;
  render();
  return true;
}

actions.chooseListing = id => {
  if (toggleComparison(+id)) {
    document.querySelector('main .shop [data-act="chooseListing:' + Number(id) + '"]')?.focus({preventScroll:true});
  }
};

function fixedSale(x) {
  return available(x) && x.kind === "Sale" && !x.auction && x.price > 0;
}

actions.compare = id => {
  if (id && !toggleComparison(+id)) return;
  showComparison(compareChoices());
};
function showComparison(choices, previewId = null) {
  if (!choices.length) {
    sheet.close();
    return;
  }
  const comparable = choices.length > 1 && choices.every(x => fixedSale(x) && x.category === choices[0].category);
  const prices = choices.map(x => x.price);
  const low = Math.min(...prices), high = Math.max(...prices);
  const summary = comparable ? '<div class="compare-summary"><div><small>Price difference</small><strong>' +
    inr(high - low) + '</strong></div><span>' + esc(choices[0].category) + ' · Listed prices</span></div>' :
    '<small>Add two or three available, fixed-price sales in the same category to compare prices.</small>';
  const cards = choices.map(x => {
    const m = meta(x), cover = photos(x)[0];
    const difference = x.price - low;
    return '<section class="compare-card"><div class="compare-cover">' +
      (cover ? '<img src="/picture/' + cover + '" alt="">' : listingIcon(x)) +
      '</div><h3>' + esc(x.title) + '</h3><strong>' + esc(priceText(x) || "No listed price") + '</strong>' +
      (comparable ? '<progress aria-label="Relative price" value="' + x.price + '" max="' + high + '"></progress>' +
        tag(difference ? inr(difference) + " above lowest" : high === low ? "Same price" : "Lowest price") : tag(x.kind)) +
      info({Availability: available(x) ? "Open" : "Unavailable", Condition: m.condition,
        Category: x.category, Expires: x.expires, Location: m.location}) +
      '<div class="row">' + btn("item:" + x.id, "Details", "arrow-up-right", "active") +
      (previewId ? "" : btn("compare:" + x.id, "Remove", "minus")) + '</div></section>';
  }).join("");
  modal("Compare listings", summary + '<div class="compare-grid">' + cards + '</div>' +
    (previewId ? btn("item:" + previewId, "Back to listing", "arrow-left") :
    row(btn("dismiss", "Keep browsing", "arrow-left"), btn("clearComparison", "Clear comparison", "x"))));
}
actions.clearComparison = () => {
  comparing = [];
  sheet.close();
  render();
};
actions.quickLook = (id) => {
  const x = listingById(id);
  if (!x) throw Error("Listing unavailable");
  const first = photos(x)[0];
  const ids = [...new Set(Array.from(document.querySelectorAll("main .shop .photo"),
    button => Number(button.dataset.act.split(":")[1])))];
  const index = ids.indexOf(x.id);
  const browse = ids.length > 1 && index >= 0;
  const next = by => "quickLook:" + ids[(index + by + ids.length) % ids.length];
  modal(x.title, '<div class="stack" id="product-preview">' +
    (browse ? row(btn(next(-1), "Previous item", "arrow-left"),
      tag((index + 1) + " / " + ids.length), btn(next(1), "Next item", "arrow-right")) : "") +
    (first ? '<img class="quick-photo" src="/picture/' + first + '" alt="Listing cover">' : "") +
    row(tag(x.kind), tag(x.state), "<strong>" + priceText(x) + "</strong>") +
    "<p>" + esc(x.description.slice(0, 200)) + "</p>" +
    row(btn("item:" + id, "View details", "arrow-right", "primary"),
      btn("compare:" + id, comparing.includes(+id) ? "Remove comparison" : "Compare", "columns-2")) + "</div>");
  if (!browse) return;
  const panel = $("#product-preview");
  let start;
  panel.addEventListener("touchstart", e => {
    start = e.touches.length === 1 ? e.touches[0] : null;
  }, {passive: true});
  panel.addEventListener("touchcancel", () => { start = null; });
  panel.addEventListener("touchend", e => {
    const from = start;
    start = null;
    if (!from || !e.changedTouches.length) return;
    const dx = e.changedTouches[0].clientX - from.clientX;
    const dy = e.changedTouches[0].clientY - from.clientY;
    if (Math.abs(dx) > Math.max(60, 2 * Math.abs(dy)))
      actions.quickLook(ids[(index + (dx < 0 ? 1 : -1) + ids.length) % ids.length]);
  });
};
let galleryImages = [], currentPhoto = 0;
function displayPhoto() {
  $("#viewer").classList.remove("magnified");
  $("#magnify").setAttribute("aria-pressed","false");
  $("#large").src = "/picture/" + galleryImages[currentPhoto];
  $("#position").textContent = (currentPhoto + 1) + " / " + galleryImages.length;
  $("#viewer .controls").hidden = galleryImages.length < 2;
}
actions.zoom = (id, index) => {
  galleryImages = photos(listingById(id));
  currentPhoto = +index;
  displayPhoto();
  $("#viewer").showModal();
};
actions.cycle = (by) => {
  currentPhoto = (currentPhoto + Number(by) + galleryImages.length) % galleryImages.length;
  displayPhoto();
};
actions.magnify=()=>{
  const zoom=$("#viewer").classList.toggle("magnified");
  $("#magnify").setAttribute("aria-pressed",String(zoom));
  const frame=$("#viewer .photo-frame");
  frame.scrollTo((frame.scrollWidth-frame.clientWidth)/2,(frame.scrollHeight-frame.clientHeight)/2);
};
actions.unzoom = () => $("#viewer").close();
$("#viewer").addEventListener("keydown", e => {
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    actions.cycle(e.key === "ArrowLeft" ? -1 : 1);
  }
});
let touchStart;
$("#large").addEventListener("touchstart", e => {
  touchStart = e.touches.length === 1 ? e.touches[0] : null;
}, {passive: true});
$("#large").addEventListener("touchend", e => {
  if($("#viewer").classList.contains("magnified")) return;
  if (!touchStart || !e.changedTouches.length) return;
  const dx = e.changedTouches[0].clientX - touchStart.clientX;
  const dy = e.changedTouches[0].clientY - touchStart.clientY;
  if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 2) actions.cycle(dx > 0 ? -1 : 1);
  touchStart = null;
});
$("#viewer").addEventListener("close", () => {
  galleryImages = [];
  $("#large").removeAttribute("src");
});
function offerForm(x) {
  if (meta(x).packages) return serviceForm(x);
  const rental = x.kind === "Rental";
  return (
    '<form id="bid" data-quote="' + x.price + '" data-id="' +
    x.id +
    '">' +
    (x.price
      ? input(
          "price",
          rental ? "Rate per unit · INR" : "Offer · INR",
          x.price,
          "number",
          true,
        )
      : "") +
    (rental
      ? rentalDates(x)
      : "") +
    input(
      "note",
      x.kind === "Service"
        ? "Package and requirements"
        : "Private note or exchange terms",
      "",
      "area",
      true,
    ) +
    submit(
      x.kind === "Service"
        ? "Request booking"
        : x.kind === "Wanted"
          ? "Respond with offer"
          : "Make offer",
    ) +
    "</form>"
  );
}
function auctionPanel(id, sale, own) {
  const top = sale.history[0];
  const minimum = top ? top.price + sale.increment : sale.opening;
  const live = sale.status === "Live";
  return '<section class="stack"><h3>Auction · ' + esc(sale.status) + '</h3>' +
    info({Deadline: stamp(sale.deadline), Starting: inr(sale.opening),
      Reserve: inr(sale.reserve), Increment: inr(sale.increment)}) +
    '<p>Only the highest bid at or above reserve wins. Bids are final. The seller can close before the first bid. Either party can cancel the winning order before handoff starts. Cancellation ends the sale.</p>' +
    (live && !own ? top?.mine ? '<strong>You lead this auction</strong>' :
      '<form id="auctionBid" data-id="' + id + '" data-version="' + (top?.id || 0) + '">' +
      input("price", "Bid at least " + inr(minimum), minimum, "number", true) +
      submit("Place bid") + '</form>' : "") +
    (live ? btn("item:" + id, "Refresh bids") : "") +
    '<details><summary>Latest bids · up to 50</summary>' +
    (sale.history.map(b => row(inr(b.price), stamp(b.stamp), b.mine ? "Your bid" : "")).join("") ||
    "<p>No bids yet</p>") + "</details></section>";
}
forms.auctionBid = async (d, f) => {
  const id = Number(f.dataset.id);
  await action("bid", {id, version: f.dataset.version, price: d.price});
  await sync();
  await actions.item(id);
};
actions.item = async (id) => {
  id = +id;
  const x = listingById(id);
  if (!x) throw Error("Listing unavailable");
  const { link, bundle, packages, poll, event_date, tiers, private:masked, rent_only, ...m } = meta(x),
    own = owned(x),
    live = available(x),
    d = await api("campus/" + id),
    pics = photos(x),
    alternatives = lowerPrices(x),
    k = x.kind,
    orders = campus().deals.filter((o) => o.l === id);
  const mine = (t) => x.mine?.split(",").includes(t);
  const op = (n, t) => btn("modify:" + n + ":" + id, t, "", "active");
  modal(
    x.title,
    '<div class="stack">' +
      (pics.length
        ? '<div class="gallery">' +
          pics
            .map(
              (i, index) =>
                '<button class="plain" data-act="zoom:' + id + ":" + index +
                '"><img loading="lazy" alt="Enlarge photo ' + (index + 1) +
                '" src="/picture/' + i + '"></button>',
            )
            .join("") +
          "</div>"
        : "") +
      row(
        tag(k),
        tag(x.state),
        tag(x.category),
        k === "Opportunity"
          ? tag(x.checked ? "Verified opportunity" : "Community submitted")
          : "",
        "<strong>" + priceText(x) + "</strong>",
      ) +
      '<p class="copy">' +
      esc(x.description) +
      "</p>" +
      (x.owner ? btn("member:" + x.owner, person(x.owner).name, "user", "active") : tag("Private requester")) +
      (masked ? tag("Matches only"):"")+(rent_only?tag("Rental only"):"")+
      (d.matches.length ? "<h3>Possible matches</h3>"+d.matches.map(listingById).filter(Boolean)
        .map(y=>btn("item:"+y.id,y.title+" · "+y.kind,"arrow-up-right","active")).join(""):"") +
      (["Sale", "Rental", "Service"].includes(k) ?
        "<small>" + (d.response_hours == null ? "No seller reply estimate yet" :
        "Average first chat reply · " + (d.response_hours || "under 0.1") +
        " h across up to 30 answered offers") + "</small>" : "") +
      (d.store ? btn("store:" + x.owner, "Visit store", "store", "active") : "") +
      (d.auction ? auctionPanel(id, d.auction, own) : "") +
      (x.flash_end ? "<p>Regular price " + inr(x.regular) +
        " · Discount ends " + stamp(x.flash_end) + "</p>" : "") +
      (bundle ? '<section class="stack"><h3>Sold together</h3>' +
        bundle.map(part => row(esc(part.label), tag(inr(part.price)))).join("") +
        "<strong>Save " + inr(bundle.reduce((sum, part) => sum + part.price, 0) - x.price) +
        " on the listed separate prices</strong></section>" : "") +
      (packages && own ? Object.entries(packages).map(([name,t]) =>
        "<details><summary>" + esc(name) + " · " + inr(name === "Basic" ? x.price : t.price) +
        "</summary>" + packageTerms(t) + "</details>").join("") : "") +
      info({ ...m, pricing: d.auction ? "Auction" : m.pricing, Expires: x.expires }) +
      (own && live && ["Sale", "Team", "Opportunity", "Service"].includes(k)
        ? publicControl("listing", id) : "") +
      (link
        ? '<a target="_blank" rel="noopener noreferrer" href="' +
          esc(link) +
          '">Open registration website ↗</a>'
        : "") +
      (k === "Group buy"
        ? '<progress max="' +
          Number(m.target) +
          '" value="' +
          x.joined +
          '"></progress>' +
          tag(x.joined + " of " + m.target + " units") +
          groupPanel(x,d.group_order,own,live)
        : "") +
      row(
        btn("saveItem:" + id, x.saved ? "Unsave" : "Save", "heart"),
        btn(
          "compare:" + id,
          comparing.includes(id) ? "Remove comparison" : "Compare",
          "columns-2",
        ),
        own ? "" : op("report", "Report"),
      ) +
      '<details><summary>Share link & QR code</summary><input readonly aria-label="Share link" value="' +
      esc(location.origin + "/#listing-" + id) +
      '"><img width="180" alt="Listing QR code" loading="lazy" src="/share/' +
      id +
      '"></details>' +
      (x.price
        ? '<details><summary>Price history</summary>' + priceChart(d.prices) +
          d.prices
            .map((v) => "<p>" + stamp(v.stamp) + " · " + inr(v.price) + "</p>")
            .join("") +
          "</details>"
        : "") +
      listingPricePanel(x) +
      alternativeCards(x, alternatives) +
      (!d.auction && !own && live && ["Sale", "Rental", "Service"].includes(k) && x.price > 1
        ? watchForm(id, d.watch) : "") +
      (own
        ? row(
            k !== "Group buy" && live && x.price && !x.flash_end && !d.auction ? op("price", "Change price") : "",
            live && k === "Sale" && !x.flash_end && !d.auction ? btn("discount:" + id, "Timed discount", "clock") : "",
            x.state === "Open" && (!d.auction || (d.auction.status === "Live" && !d.auction.history.length)) ? op("close", "Close listing") : "",
            k !== "Group buy" && !d.auction && !live && ["Sold", "Closed", "Open"].includes(x.state)
              ? op("relist", "Relist")
              : "",
          ) +
          (pics.length < 5
            ? '<form id="picture" data-id="' +
              id +
              '"><input name="picture" aria-label="Photo" type="file" required accept="image/png,image/jpeg,image/webp">' +
              submit("Add photo") +
              "</form>"
            : "")
        : "") +
      (S.me.admin
        ? row(
            op("hide", x.hidden ? "Restore listing" : "Hide listing"),
            k === "Opportunity"
              ? op(
                  "verify",
                  x.checked ? "Remove verification" : "Verify opportunity",
                )
              : "",
          )
        : "") +
      (k === "Rental" ? calendarPanel(x, d, own) : "") +
      radarDetail(x,d,own,live) +
      orders.map(orderLink).join("") +
      (!masked && !d.auction && live &&
      !own &&
      !["Post", "Opportunity", "Group buy", "Team"].includes(k) &&
      !orders.some((y) => y.stage === "Offered")
        ? offerForm(x)
        : "") +
      (live
        ? row(
            op("like", (mine("like") ? "Unlike" : "Like") + " · " + x.likes),
            k === "Team"
              ? op("join", mine("join") ? "Leave" : "Join")
              : "",
            k === "Opportunity"
              ? op("applied", mine("applied") ? "Undo applied" : "Mark applied")
              : "",
          )
        : "") +
      d.reviews
        .map((v) => "<p>" + v.stars + "/5 · " + esc(v.feedback) + "</p>")
        .join("") +
      (live && !masked
        ? '<form id="respond" data-id="' +
          id +
          '">' +
          input("body", "Public comment", "", "text", true) +
          submit("Comment") +
          "</form>"
        : "") +
      d.comments
        .map(
          (v) => "<p>" + esc(person(v.u).name) + " · " + esc(v.body) + "</p>",
        )
        .join("") +
      row(
        ...items()
          .filter(
            (y) => y.category === x.category && y.id !== id && available(y) && !alternatives.includes(y),
          )
          .slice(0, 3)
          .map((y) => btn("item:" + y.id, y.title, "arrow-right", "link")),
      ) +
      "</div>",
  );
  if (packages) bindService(x);
  if (k === "Rental") bindCalendar(x, d);
  if (!x.hidden) await action("view", { id });
};
actions.modify = async (n, id) => {
  const x = listingById(id),
    d = { id: +id };
  if (n === "report")
    d.body = prompt(
      "Describe the issue, including any academic integrity concern.",
    );
  if (n === "price") d.price = prompt("New INR price");
  if (n === "relist") d.expires = prompt("New expiry YYYY-MM-DD");
  if (n === "join" && x.kind === "Group buy" && !x.mine?.includes("join"))
    d.qty = prompt("How many units?", "1");
  if (Object.values(d).includes(null)) return;
  if (
    ["close", "hide", "verify"].includes(n) &&
    !confirm("Confirm this listing change?")
  )
    return;
  await action(n, d);
  await sync();
  await actions.item(id);
  if (n === "report") toast("Report submitted");
};
forms.respond = async (d, f) => {
  await action("comment", { id: +f.dataset.id, ...d });
  await actions.item(f.dataset.id);
};
actions.discount = (id) => modal("Timed discount",
  '<form id="flash" data-id="' + Number(id) + '">' +
  input("price", "Discounted price · INR", "", "number", true) +
  input("minutes", "Duration in minutes · up to 10080", "60", "number", true) +
  "<p>The original price returns automatically. Submitted offers keep their quoted amounts.</p>" +
  submit("Start discount") + "</form>");
forms.flash = async (d, f) => {
  const id = Number(f.dataset.id);
  await action("flash", {id, ...d});
  await sync();
  await actions.item(id);
};
forms.bid = async (d, f) => {
  const { deal: id } = await action("offer", { id: +f.dataset.id, quote: +f.dataset.quote, ...d });
  await sync();
  await actions.order(id);
};
function orderLink(o) {
  return btn(
    "order:" + o.id,
    o.title +
      " · " +
      o.stage +
      " · " +
      person(o.owner === S.me.id ? o.u : o.owner).name + (o.unread ? " · " + o.unread + " unread" : ""),
    "package",
    "card",
  );
}
const orderFilters = ["All orders", "Offers", "Review offers", "Pickups", "Unread", "Completed", "Cancelled"];
const orderBatch = 20;

const orderSides = ["All activity", "My listings", "My requests"];
const orderSorts = ["Newest first", "Oldest first", "Most unread"];
function orderBucket(o, filter) {
  switch (filter) {
    case "Offers": return o.stage === "Offered";
    case "Review offers": return o.stage === "Offered" && o.owner === S.me.id;
    case "Pickups": return ["Reserved", "Booked"].includes(o.stage) && o.kind !== "Service";
    case "Unread": return o.unread > 0;
    case "Completed": return o.stage === "Completed";
    case "Cancelled": return ["Cancelled", "Declined"].includes(o.stage);
    default: return true;
  }
}

function orderResults(query, filter, limit, side = orderSides[0], sort = orderSorts[0]) {
  const terms = query.trim().toLowerCase().split(/\s+/);
  const names = terms[0] ? new Map(S.people.map(p => [p.id, p.name])) : null;
  const matches = campus().deals.filter(o => {
    if (!orderBucket(o, filter)) return false;
    if (side === "My listings" && o.owner !== S.me.id) return false;
    if (side === "My requests" && o.u !== S.me.id) return false;
    if (!terms[0]) return true;
    const peer = names.get(o.owner === S.me.id ? o.u : o.owner);
    const content = [o.title, peer, o.kind, o.stage, o.pickup?.place].join(" ").toLowerCase();
    return terms.every(word => content.includes(word));
  });
  if (sort === "Oldest first") matches.sort((a,b) => a.id - b.id);
  if (sort === "Most unread") matches.sort((a,b) => b.unread - a.unread || b.id - a.id);
  const shown = Math.min(limit, matches.length);
  return '<small role="status">' + (matches.length === 1 ? "1 order" : shown ? shown + " of " + matches.length + " orders" :
    "No matching orders. Try another search or clear the filters.") + "</small>" +
    matches.slice(0, shown).map(orderLink).join("") +
    (shown < matches.length ? btn("moreOrders", "Show more orders", "chevron-down") : "");
}

const orderShortcuts = [
  ["Review offers", "Offers to review", "inbox"],
  ["Unread", "Unread threads", "message-circle"],
  ["Pickups", "Pickup orders", "package"],
];

function orderOverview(filter) {
  return '<div class="order-overview" role="group" aria-label="All order shortcuts">' +
    orderShortcuts.map(([stage, label, symbol]) => {
      const count = campus().deals.reduce((n,o) => n + Number(orderBucket(o,stage)), 0);
      return '<button type="button" data-act="orderShortcut:' + stage +
        '" aria-pressed="' + (filter === stage) + '">' +
        icon(symbol) + '<span>' + label + '</span><strong>' + count + '</strong></button>';
    }).join("") + "</div>";
}

// These totals cover the whole inbox, so opening one clears narrower filters.
actions.orderShortcut = stage => {
  if (!orderShortcuts.some(([key]) => key === stage)) return;
  const select = $("#orderStage");
  const next = select.value === stage ? orderFilters[0] : stage;
  $("#orderQuery").value = "";
  $("#orderSide").value = orderSides[0];
  $("#orderSort").value = next === "Unread" ? "Most unread" : orderSorts[0];
  select.value = next;
  refreshOrders();
};

views.Orders = () => {
  // Preserve the current view across live updates without persisting searches.
  const previous = $("#orderTools");
  const sameMember = previous?.dataset.member === String(S.me.id);
  const query = sameMember ? $("#orderQuery").value : "";
  const filter = sameMember ? $("#orderStage").value : orderFilters[0];
  const side = sameMember ? $("#orderSide").value : orderSides[0];
  const sort = sameMember ? $("#orderSort").value : orderSorts[0];
  const options = (values, current) => values.map(label =>
    "<option" + (label === current ? " selected" : "") + ">" + label + "</option>").join("");
  const limit = sameMember ? Number(previous.dataset.limit) : orderBatch;
  return row(title("Orders & offers"), btn("pickupSchedule","Pickup schedule","calendar","active"), btn("insights","My insights","chart-column","active")) +
    "<p>Handoffs require both participants. Campusly does not move funds.</p>" +
    (campus().deals.length ?
      orderOverview(filter) +
      '<div class="row" id="orderTools" data-member="' + S.me.id + '" data-limit="' + limit + '">' +
      '<input type="search" id="orderQuery" aria-label="Search orders" placeholder="Item, member or pickup location" value="' +
      esc(query) + '"><select id="orderStage" aria-label="Filter orders">' +
      options(orderFilters, filter) + '</select><select id="orderSide" aria-label="Order role">' +
      options(orderSides, side) + '</select><select id="orderSort" aria-label="Sort orders">' +
      options(orderSorts, sort) +
      "</select>" + btn("resetOrders", "Clear filters", "rotate-ccw") + "</div>" +
      '<div class="stack" id="orderResults">' + orderResults(query, filter, limit, side, sort) + "</div>" :
      empty("Offers and bookings will appear here."));
};

function refreshOrders(limit = orderBatch) {
  $("#orderTools").dataset.limit = limit;
  for (const [stage] of orderShortcuts) {
    $(`[data-act="orderShortcut:${stage}"]`)?.setAttribute("aria-pressed", String($("#orderStage").value === stage));
  }
  $("#orderResults").innerHTML = orderResults($("#orderQuery").value, $("#orderStage").value, limit, $("#orderSide").value, $("#orderSort").value);
  icons();
}
document.addEventListener("input", e => {
  if (e.target.id === "orderQuery") refreshOrders();
});
document.addEventListener("change", e => {
  if (["orderStage", "orderSide", "orderSort"].includes(e.target.id)) refreshOrders();
});
actions.resetOrders = () => {
  $("#orderQuery").value = "";
  for (const id of ["orderStage", "orderSide", "orderSort"]) $("#" + id).selectedIndex = 0;
  refreshOrders();
  $("#orderQuery").focus();
};
actions.moreOrders = () => {
  const count = Number($("#orderTools").dataset.limit);
  refreshOrders(count + orderBatch);
  $("#orderResults").querySelectorAll(".card")[count]?.focus();
};
const threadHTML = (msgs) =>
  msgs
    .map(
      (x) =>
        '<p class="line"><b>' +
        esc(person(x.u).name) +
        "</b> · " +
        stamp(x.stamp) +
        "<br>" +
        esc(x.body) +
        "</p>",
    )
    .join("");
actions.order = async (id) => {
  const {order: o, messages: msgs} = await api("thread/" + id + "?detail=true");
  const owner = o.owner === S.me.id,
    confirmed = owner ? o.seller_ok : o.buyer_ok;
  markChannel("order",id,msgs);
  const op = (n, t) => btn("orderAction:" + n + ":" + id, t, "", "active");
  modal(
    o.title,
    '<div class="stack">' +
      row(
        tag(o.stage),
        tag(o.kind),
        tag(o.price ? inr(o.price) + (o.unit ? " total" : o.starts ? " / day" : "") : "No cash"),
      ) +
      "<p>" +
      esc(o.note) +
      "</p>" +
      (o.unit ? row(tag(o.units + " × " + inr(o.rate) + " per " + o.unit)) : "") +
      info({ From: person(o.u).name, Pickup: o.unit === "Hour" ? o.begins : o.starts,
        Return: o.unit === "Hour" ? o.until_at : o.ends }) +
      pickupPanel(o,owner) +
      "<small>Confirm only after the exchange or delivery. This records a handoff, not payment.</small>" +
      row(
        owner && o.stage === "Offered" ? op("accept", "Accept & reserve") : "",
        ["Offered", "Booked", "Reserved"].includes(o.stage) && !o.buyer_ok && !o.seller_ok
          ? op("cancel", "Cancel offer")
          : "",
        ["Booked", "Reserved", "Returning"].includes(o.stage) && o.dispute !== "Open" && (!o.pickup || confirmed || (!owner && o.pickup.status==="Agreed"))
          ? confirmed
            ? tag("Waiting for the other person")
            : op(
                "confirm",
                o.stage === "Returning" ? "Confirm return" : "Confirm handoff",
              )
          : "",
        !owner && o.stage === "Borrowed" ? op("return", "Record return") : "",
        op("refresh", "Refresh order"),
      ) +
      (o.service_terms ? serviceOrder(o, owner) : "") +
      (o.kind === "Rental" ? rentalReturn(o) : "") +
      (!owner && !o.stars && o.stage === "Completed"
        ? '<form id="rate" data-id="' +
          id +
          '">' +
          input("stars", "Stars", "", ["5", "4", "3", "2", "1"]) +
          input("body", "Public review", "", "text", true) +
          submit("Post rating") +
          "</form>"
        : "") +
      '<div id="dealMessages">' +
      olderChannel("order",id,msgs) + threadHTML(msgs) +
      '</div><form id="talk" data-id="' +
      id +
      '">' +
      input("body", "Private message", "", "text", true) +
      submit("Send message") +
      "</form></div>",
  );
};
async function updateOrder(n, id, data = {}) {
  const o = orderById(id);
  if (n !== "refresh") await action(n, { id: o.l, deal: o.id, ...data });
  await sync();
  await actions.order(id);
}
forms.talk = async (d, f) => {
  const o = orderById(f.dataset.id);
  await channelSend("order",o.id,d,payload=>action("talk",{id:o.l,deal:o.id,...payload}));
  await updateOrder("refresh",o.id);
};
forms.rate = (d, f) => updateOrder("review", f.dataset.id, d);
actions.orderAction = (n, id) => {
  if (n === "return") {
    const body = prompt("Describe the returned item condition");
    if (body) return updateOrder(n, id, { body });
    return;
  }
  if (n === "refresh" || confirm("Confirm this action?"))
    return updateOrder(n, id);
};
const profileFields = [
  "headline",
  "college",
  "department",
  "year",
  "graduation",
  "bio",
  "skills",
  "interests",
  "education",
  "experience",
  "portfolio",
  "github",
  "linkedin",
  "certifications",
  "achievements",
  "preferences",
  "photo",
];
actions.savedItems = async () => {
  await go("Market");
  section = "Saved";
  render();
};
const adminView = views.Admin,
  accountView = views.Profile,
  ledgerView = views.Payments;
views.Admin = () =>
  adminView() +
  "<details><summary>Moderate campus listings</summary>" +
  items()
    .map((x) =>
      btn(
        "item:" + x.id,
        "#" + x.id + " · " + x.title + (x.hidden ? " (hidden)" : ""),
      ),
    )
    .join("") +
  "</details>";
views.Profile = () => {
  const p = JSON.parse(S.me.profile),
    count = profileFields.filter((k) => p[k]).length;
  return (
    '<div class="card stack"><b>Portfolio · ' +
    count +
    " / " +
    profileFields.length +
    ' fields</b><progress max="' +
    profileFields.length +
    '" value="' +
    count +
    '"></progress>' +
    btn("passport:" + S.me.id,"View Passport","user","primary") +
    btn("print", "Print or save PDF", "printer") +
    "</div>" +
    btn(campus().store ? "store:" + S.me.id : "editStore", campus().store ? "My store" : "Create store", "store", "active") +
    accountView()
  );
};
actions.print = () => window.print();
views.Payments = () =>
  ledgerView() +
  title("Recorded campus handoffs") +
  "<p>Agreed amounts, not verified payments.</p>" +
  row(
    ...["Sale", "Service", "Wanted"].map((k) =>
      tag(
        k +
          " · " +
          inr(
            campus()
              .deals.filter(
                (x) =>
                  x.kind === k &&
                  x.stage === "Completed" &&
                  (k === "Wanted" ? x.u : x.owner) === S.me.id,
              )
              .reduce((s, x) => s + x.price, 0),
          ),
      ),
    ),
  ) +
  btn("go:Orders", "View orders", "package");
function openLink() {
  const m = location.hash.match(/^#(listing|store|passport)-(\d+)$/);
  if (m && S) {
    history.replaceState(null, "", location.pathname);
    actions[m[1] === "listing" ? "item" : m[1]](+m[2]).catch((e) => toast(e.message));
  }
}
window.addEventListener("hashchange", openLink);
