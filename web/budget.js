// Private in-dialog estimate. No reservations, offers or account writes.
function budgetShares(total, people) {
  const base = Math.floor(total / people);
  const extra = total % people;
  if (!extra) return inr(base) + (people > 1 ? " each" : "");
  return extra + " × " + inr(base + 1) + " + " + (people - extra) + " × " + inr(base);
}

// Reserve essentials first, then maximize the number of remaining purchases.
function budgetFit(choices, cap) {
  const pinned = choices.filter(box => box.disabled);
  const reserved = pinned.reduce((sum, box) => sum + Number(box.dataset.cost), 0);
  const keep = new Set(pinned);
  let left = cap - reserved;
  for (const box of choices.filter(box => !box.disabled)
    .sort((a, b) => Number(a.dataset.cost) - Number(b.dataset.cost))) {
    const cost = Number(box.dataset.cost);
    if (cost <= left) {
      keep.add(box);
      left -= cost;
    }
  }
  return {keep, reserved, left};
}

actions.pinBudget = id => {
  if (!/^\d+$/.test(id)) return;
  const root = $("#budgetPlan");
  const box = root?.querySelector("#budgetItem" + id);
  if (!box) return;
  const pin = root.querySelector('[data-act="pinBudget:' + id + '"]');
  box.disabled = !box.disabled;
  if (box.disabled) box.checked = true;
  pin.setAttribute("aria-pressed", String(box.disabled));
  root.querySelector('[data-act="undoBudget"]').hidden = true;
  updateBudget(root);
};

actions.undoBudget = () => {
  const root = $("#budgetPlan");
  const undo = root.querySelector('[data-act="undoBudget"]');
  if (undo.hidden) return;
  for (const box of root.querySelectorAll("[data-cost]")) {
    box.checked = box.disabled || box.dataset.previous === "true";
  }
  undo.hidden = true;
  updateBudget(root);
  root.querySelector('[data-act="fitBudget"]').focus();
};

// Group smaller categories so the legend stays readable on a narrow phone.
function budgetBreakdown(selected, total) {
  if (!total) return "";
  const amounts = new Map();
  for (const box of selected) {
    const key = box.dataset.category || "Uncategorized";
    amounts.set(key, (amounts.get(key) || 0) + Number(box.dataset.cost));
  }
  const groups = [...amounts].sort((a,b) => b[1] - a[1]);
  if (groups.length > 4) {
    const rest = groups.splice(3);
    groups.push(["Other (" + rest.length + " categories)", rest.reduce((n,x) => n + x[1], 0)]);
  }
  let offset = 0;
  const rings = groups.map(([, cost], i) => {
    const share = 100 * cost / total;
    const arc = `<circle class="slice-${i}" cx="60" cy="60" r="48" pathLength="100"
      stroke-dasharray="${share} ${100-share}" stroke-dashoffset="-${offset}"/>`;
    offset += share;
    return arc;
  }).join("");
  const legend = groups.map(([label, cost], i) =>
    `<li><i class="slice-${i}" aria-hidden="true"></i><span>${esc(label)}</span>
    <b>${inr(cost)} · ${Math.round(cost * 100 / total)}%</b></li>`).join("");
  return `<div class="budget-mix"><strong>Spending by category</strong>
    <svg viewBox="0 0 120 120" aria-hidden="true"><g transform="rotate(-90 60 60)" fill="none" stroke-width="16">${rings}</g>
    <text x="60" y="59" text-anchor="middle">${selected.length}</text>
    <text x="60" y="75" text-anchor="middle">${selected.length === 1 ? "item" : "items"}</text></svg>
    <ul>${legend}</ul></div>`;
}

function updateBudget(root, fit = false) {
  const limit = root.querySelector("#spendLimit");
  const people = root.querySelector("#shareCount");
  const output = root.querySelector("output");
  const choices = [...root.querySelectorAll("[data-cost]")];
  const capped = limit.value !== "";
  const perPerson = root.querySelector("#budgetMode").value === "person";
  const cap = limit.valueAsNumber * (perPerson ? people.valueAsNumber : 1);
  const validLimit = capped && limit.validity.valid;
  root.querySelector('[data-act="fitBudget"]').disabled = !validLimit || !people.validity.valid;
  if (!limit.validity.valid || !people.validity.valid) {
    output.textContent = "Enter a whole rupee amount and 1–50 people.";
    return;
  }
  const plan = budgetFit(choices, cap);
  if (fit && validLimit) {
    for (const box of choices) {
      box.dataset.previous = String(box.checked);
      box.checked = plan.keep.has(box);
    }
    root.querySelector('[data-act="undoBudget"]').hidden = false;
  }
  const selected = choices.filter(box => box.checked);
  const total = selected.reduce((sum, box) => sum + Number(box.dataset.cost), 0);
  const balance = !capped ? "Set a limit to see what fits" : total > cap ?
    inr(total - cap) + " over budget" : inr(cap - total) + " left";
  output.innerHTML = '<div class="budget-summary"><small>ESTIMATED TOTAL</small><strong>' +
    inr(total) + '</strong><span>' + selected.length + ' of ' + choices.length + ' selected</span>' +
    (perPerson && capped ? '<small>GROUP LIMIT · ' + inr(cap) + '</small>' : "") +
    (capped ? '<progress aria-label="Budget used" max="' + Math.max(1, cap) +
      '" value="' + total + '"></progress>' : "") +
    '<b>' + balance + '</b></div>' +
    (choices.some(box => box.disabled) ? '<div class="budget-reserved">' +
      '<b>Pinned · ' + inr(plan.reserved) + '</b>' +
      (capped && plan.reserved > cap ? '<span>Unpin items or add ' + inr(plan.reserved - cap) +
        ' to cover essentials.</span>' : "") + '</div>' : "") +
    (people.valueAsNumber > 1 && total ? '<div class="budget-shares">' +
      '<span>Split between ' + people.valueAsNumber +
      '</span><strong>' + budgetShares(total, people.valueAsNumber) + '</strong></div>' : "") +
    budgetBreakdown(selected, total);
}

actions.fitBudget = () => updateBudget($("#budgetPlan"), true);
actions.budgetPlan = () => {
  const saved = items().filter(x => x.saved && fixedSale(x) && !owned(x))
    .sort((a, b) => a.price - b.price || a.id - b.id);
  if (!saved.length) {
    modal("Plan a budget", empty("Save an available fixed-price sale from another student to start planning.") +
      btn("go:Market", "Browse marketplace", "shopping-bag", "primary"));
    return;
  }
  const rows = saved.map(x => '<div class="budget-item"><label class="budget-choice">' +
    '<input type="checkbox" checked id="budgetItem' + x.id + '" data-cost="' + x.price + '" data-category="' + esc(x.category || "Uncategorized") + '" aria-label="' + esc(x.title) + '">' +
    '<span>' + esc(x.title) + '<small>' + esc(x.category) + '</small></span>' +
    '<strong>' + inr(x.price) + '</strong></label>' +
    '<button type="button" class="budget-pin" aria-pressed="false" data-act="pinBudget:' + x.id +
    '" aria-label="Pin ' + esc(x.title) + '" title="Keep in budget">' + icon("pin") + 'Pin</button></div>').join("");
  modal("Plan a budget", '<section id="budgetPlan" class="stack">' +
    '<div class="budget-fields">' +
    '<label>Budget (₹)<input id="spendLimit" type="number" inputmode="numeric" min="0" max="999999999" placeholder="Optional"></label>' +
    '<label>People<input id="shareCount" type="number" inputmode="numeric" min="1" max="50" value="1" required></label></div>' +
    '<label class="budget-mode">Apply budget to<select id="budgetMode"><option value="group">Whole group</option><option value="person">Each person</option></select></label>' +
    '<output aria-live="polite"></output>' +
    row("<strong>Saved sales</strong>", '<button type="button" data-act="undoBudget" hidden>Undo fit</button>', btn("fitBudget", "Fit most items", "calculator", "active")) +
    '<div>' + rows + '</div><small>Pin essentials to keep them selected. Fit most items uses the remaining money for the cheapest sales. Prices are estimates for one of each item. Closing clears this plan.</small></section>');
  const root = $("#budgetPlan");
  root.addEventListener("input", event => {
    if (event.target.hasAttribute("data-cost")) root.querySelector('[data-act="undoBudget"]').hidden = true;
    updateBudget(root);
  });
  updateBudget(root);
};
