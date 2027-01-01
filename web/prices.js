// Explore current asking prices using the listings already visible to this member.
let priceScope = "", priceCategory = "", priceCap = null;

function saleStats(sales) {
  const values = sales.map(x => x.price).sort((a, b) => a - b);
  if (!values.length) return null;
  const last = values.length - 1;
  const median = (values[Math.floor(last / 2)] + values[Math.ceil(last / 2)]) / 2;
  const low = values[0], high = values[last];
  const size = Math.min(6, high + 1);
  const bands = Array.from({length: size}, (_, i) => ({
    end: Math.floor((high + 1) * (i + 1) / size) - 1,
    count: 0
  }));
  for (const value of values) bands.find(band => value <= band.end).count++;
  return {low, high, median, bands};
}

function priceExplorer(listings) {
  const scope = JSON.stringify([S.me.id, section, selectedCampus, searchText]);
  if (scope !== priceScope) {
    priceScope = scope;
    priceCategory = "";
    priceCap = null;
  }
  const sales = listings.filter(fixedSale);
  if (!sales.length) return {html: "", results: listings};
  const categories = [...new Set(sales.map(x => x.category))].sort();
  if (!categories.includes(priceCategory)) priceCategory = "";
  const pool = priceCategory ? sales.filter(x => x.category === priceCategory) : sales;
  const {high, median, bands} = saleStats(pool);
  const peak = Math.max(...bands.map(b => b.count));
  const cap = priceCap ?? high;
  const results = priceCategory || priceCap !== null ? pool.filter(x => x.price <= cap) : listings;
  const bars = bands.map((b,i) => {
    const start = i ? bands[i-1].end + 1 : 0;
    const label = inr(start) + "–" + inr(b.end) + ": " + b.count + " listings";
    return `<span title="${esc(label)}" data-start="${start}" class="${start <= cap ? "within" : ""}">
      <b>${b.count}</b><svg viewBox="0 0 40 54" preserveAspectRatio="none" aria-hidden="true">
      <rect x="0" y="${52 - 50*b.count/peak}" width="40" height="${2 + 50*b.count/peak}" rx="4"/></svg></span>`;
  }).join("");
  const options = categories.map(c => '<option' + (c === priceCategory ? " selected" : "") + ">" + esc(c) + "</option>").join("");
  const html = `<section class="price-explorer" aria-label="Price explorer">
    <div class="price-overview">
      <div class="price-eyebrow">${icon("chart-column")} PRICE EXPLORER</div>
      <div class="price-median">${inr(median)}</div>
      <span>Median asking price · ${pool.length} active ${pool.length === 1 ? "sale" : "sales"}</span>
      <select id="priceCategory" aria-label="Sale category"><option value="">All sale categories</option>${options}</select>
    </div>
    <div class="price-distribution">
      <div class="row between"><label for="priceRange">Spending limit</label>
        <output for="priceRange">${priceCap === null ? "Any price" : inr(cap)}</output></div>
      <div class="price-bars" aria-hidden="true">${bars}</div>
      <input type="range" id="priceRange" min="0" max="${Math.max(high,cap)}" value="${cap}" aria-valuetext="${inr(cap)}">
      <div class="row between"><small>₹0</small><small>${inr(Math.max(high,cap))}</small></div>
    </div>
    ${priceCap !== null || priceCategory ? '<div class="price-reset">' + results.length + ' matching sales' +
      btn("resetPrice", "Reset prices", "x") + '</div>' : ""}
  </section>`;
  return {html, results};
}

function applyPrices(category, cap, focus) {
  priceCategory = category;
  priceCap = cap;
  take = 12;
  render();
  $(focus)?.focus({preventScroll:true});
}
actions.resetPrice = () => applyPrices("", null, "#priceCategory");
document.addEventListener("input", e => {
  if (e.target.id !== "priceRange") return;
  const value = inr(e.target.valueAsNumber);
  e.target.setAttribute("aria-valuetext", value);
  $(".price-distribution output").textContent = value;
  for (const bar of document.querySelectorAll(".price-bars [data-start]"))
    bar.classList.toggle("within", Number(bar.dataset.start) <= e.target.valueAsNumber);
});
document.addEventListener("change", e => {
  if (e.target.id === "priceCategory") applyPrices(e.target.value, null, "#priceCategory");
  if (e.target.id === "priceRange") applyPrices(priceCategory, e.target.valueAsNumber, "#priceRange");
});

function lowerPrices(x) {
  if (!fixedSale(x) || owned(x)) return [];
  const condition = meta(x).condition;
  const matches = y => Boolean(condition && meta(y).condition === condition);
  return items().filter(y => fixedSale(y) && !owned(y) && onCampus(y.owner) &&
    y.category === x.category && y.price < x.price)
    .sort((a,b) => matches(b) - matches(a) || a.price - b.price || b.id - a.id)
    .slice(0, 3);
}

function alternativeCards(x, options) {
  if (!options.length) return "";
  return '<section class="alternatives"><h3>Lower prices in ' + esc(x.category) +
    '</h3><small>Matching condition first. Models and accessories may differ.</small>' +
    options.map(y => {
      const cover = photos(y)[0];
      return '<div class="alternative"><div class="alt-image">' +
        (cover ? '<img loading="lazy" src="/picture/' + cover + '" alt="">' : listingIcon(y)) +
        '</div><div><strong>' + esc(y.title) + '</strong><div>' + inr(y.price) +
        ' · ' + esc(meta(y).condition || "Condition unknown") + '</div><b>' +
        inr(x.price - y.price) + ' less</b></div>' +
        btn("previewPair:" + x.id + ":" + y.id, "Compare pair", "columns-2", "active") + '</div>';
    }).join("") + '</section>';
}

actions.previewPair = (id, other) => {
  const x = listingById(id);
  const y = x && lowerPrices(x).find(option => option.id === +other);
  if (!y) throw Error("This comparison is no longer available");
  showComparison([x, y], x.id);
};
