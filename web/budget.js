// Private in-dialog estimate. No reservations, offers or account writes.
function budgetShares(total, people) {
  const base = Math.floor(total / people);
  const extra = total % people;
  if (!extra) return inr(base) + (people > 1 ? " each" : "");
  return extra + " × " + inr(base + 1) + " + " + (people - extra) + " × " + inr(base);
}

function updateBudget(root, fit = false) {
  const limit = root.querySelector("#spendLimit");
  const people = root.querySelector("#shareCount");
  const output = root.querySelector("output");
  const choices = [...root.querySelectorAll("[data-cost]")];
  const capped = limit.value !== "";
  const cap = limit.valueAsNumber;
  const validLimit = capped && limit.validity.valid;
  root.querySelector('[data-act="fitBudget"]').disabled = !validLimit;
  if (!limit.validity.valid || !people.validity.valid) {
    output.textContent = "Enter a whole rupee amount and 1–50 people.";
    return;
  }
  // With positive prices, taking the lowest prices first maximizes item count.
  if (fit && validLimit) {
    let remaining = cap;
    for (const box of choices) {
      box.checked = Number(box.dataset.cost) <= remaining;
      if (box.checked) remaining -= Number(box.dataset.cost);
    }
  }
  const selected = choices.filter(box => box.checked);
  const total = selected.reduce((sum, box) => sum + Number(box.dataset.cost), 0);
  const balance = !capped ? "Set a limit to see what fits" : total > cap ?
    inr(total - cap) + " over budget" : inr(cap - total) + " left";
  output.innerHTML = '<div class="budget-summary"><small>ESTIMATED TOTAL</small><strong>' +
    inr(total) + '</strong><span>' + selected.length + ' of ' + choices.length + ' selected</span>' +
    (capped ? '<progress aria-label="Budget used" max="' + Math.max(1, cap) +
      '" value="' + total + '"></progress>' : "") +
    '<b>' + balance + '</b></div>' +
    (people.valueAsNumber > 1 && total ? '<div class="budget-shares">' +
      '<span>Split between ' + people.valueAsNumber +
      '</span><strong>' + budgetShares(total, people.valueAsNumber) + '</strong></div>' : "");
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
  const rows = saved.map(x => '<label class="budget-choice">' +
    '<input type="checkbox" checked data-cost="' + x.price + '" aria-label="' + esc(x.title) + '">' +
    '<span>' + esc(x.title) + '<small>' + esc(x.category) + '</small></span>' +
    '<strong>' + inr(x.price) + '</strong></label>').join("");
  modal("Plan a budget", '<section id="budgetPlan" class="stack">' +
    '<output aria-live="polite"></output><div class="budget-fields">' +
    '<label>Budget (₹)<input id="spendLimit" type="number" inputmode="numeric" min="0" max="999999999" placeholder="Optional"></label>' +
    '<label>People<input id="shareCount" type="number" inputmode="numeric" min="1" max="50" value="1" required></label></div>' +
    row("<strong>Saved sales</strong>", btn("fitBudget", "Fit most items", "calculator", "active")) +
    '<div>' + rows + '</div><small>Fit most items selects the cheapest saved sales first. Prices are estimates for one of each item. Closing clears this plan.</small></section>');
  const root = $("#budgetPlan");
  root.addEventListener("input", () => updateBudget(root));
  updateBudget(root);
};
