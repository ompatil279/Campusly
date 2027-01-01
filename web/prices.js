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

// Compare against other active listings. Never count the current listing or my own stock.
function listingBenchmarks(x) {
  if (!fixedSale(x) || !onCampus(x.owner) || !x.category) return [];
  const peers = items().filter(y => y.id !== x.id && fixedSale(y) &&
    !owned(y) && onCampus(y.owner) && y.category === x.category);
  const condition = meta(x).condition;
  const groups = [];
  if (condition) {
    const same = peers.filter(y => meta(y).condition === condition);
    if (same.length >= 3 && same.length !== peers.length) {
      groups.push({label: "Condition: " + condition, sales: same});
    }
  }
  if (peers.length >= 3) {
    groups.push({label: x.category + " · all conditions", sales: peers});
  }
  return groups.map(({label, sales}) => ({
    label, count: sales.length, ...saleStats(sales),
    cheaper: sales.filter(y => y.price < x.price).length
  }));
}

function priceDistance(price, median) {
  if (price === median) return "At the median";
  return inr(Math.abs(price - median)) + (price < median ? " below" : " above") + " the median";
}

function priceGauge(price, stats) {
  const {low, median, high, cheaper, count} = stats;
  const start = Math.min(low, price), end = Math.max(high, price);
  const point = n => start === end ? 160 : 10 + Math.round(300 * (n - start) / (end - start));
  return `<div class="ask-summary"><strong>${priceDistance(price, median)}</strong>
    <span>${cheaper} of ${count} listed for less</span></div>
    <svg class="ask-gauge" viewBox="0 0 320 32" aria-hidden="true">
      <path d="M10 16H310" stroke="currentColor" stroke-opacity=".18" stroke-width="6" stroke-linecap="round"/>
      <path d="M${point(low)} 16H${point(high)}" stroke="currentColor" stroke-width="6" stroke-linecap="round"/>
      <path d="M${point(median)} 3v26" stroke="var(--ink)" stroke-width="3"/>
      <circle cx="${point(price)}" cy="16" r="7" fill="currentColor" stroke="var(--paper)" stroke-width="3"/>
    </svg>
    <div class="ask-stats"><span>Low<b>${inr(low)}</b></span><span>Median<b>${inr(median)}</b></span><span>High<b>${inr(high)}</b></span></div>`;
}

function listingPricePanel(x) {
  const groups = listingBenchmarks(x);
  if (!groups.length) return "";
  return `<section class="ask-panel" aria-label="Asking price comparison">
    <div class="row between"><strong>Price snapshot</strong><span class="tag">● Listed at ${inr(x.price)}</span></div>
    ${groups.map(g => `<div class="ask-group"><small>${esc(g.label)}</small>${priceGauge(x.price,g)}</div>`).join("")}
    <small>Other active asking prices in your campus filter. Models and accessories can differ. These are not completed sales.</small>
    ${offerPreview(x, groups[0])}
    </section>`;
}

// A local what-if calculation. Never populate or submit the order form.
function offerEstimate(asking, median, value) {
  if (!Number.isSafeInteger(value) || value < 1 || value > asking)
    return "Enter a whole rupee amount from ₹1 to " + inr(asking) + ".";
  const difference = asking - value;
  const percent = (100 * difference / asking).toFixed(1);
  return (difference ? inr(difference) + " less (" + percent + "%)" : "At asking price") +
    " · " + priceDistance(value, median);
}

function offerPreview(x, group) {
  if (owned(x) || x.price <= 1) return "";
  return `<div class="offer-preview" data-median="${group.median}">
    <label>Try an offer (₹)
      <input type="number" inputmode="numeric" min="1" step="1" max="${x.price}" value="${x.price}" id="previewAmount">
    </label>
    <div class="row">${[5,10,15].map(n => btn("previewDiscount:"+n,n+"% off","","active")).join("")}</div>
    <output for="previewAmount" aria-live="polite">${offerEstimate(x.price, group.median, x.price)}</output>
    <small>Compared with ${esc(group.label)}. Only you see this estimate. No offer is sent.</small>
  </div>`;
}

function refreshOfferPreview(field) {
  const panel = field.closest(".offer-preview");
  panel.querySelector("output").textContent =
    offerEstimate(Number(field.max), Number(panel.dataset.median), field.valueAsNumber);
}
document.addEventListener("input", e => {
  if (e.target.id === "previewAmount") refreshOfferPreview(e.target);
});
actions.previewDiscount = percent => {
  const field = $("#previewAmount");
  if (!field || !["5","10","15"].includes(percent)) return;
  field.value = Math.max(1, Math.round(Number(field.max) * (100 - Number(percent)) / 100));
  refreshOfferPreview(field);
};
