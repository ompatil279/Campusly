function rentalDates(x) {
  const hours = Array.from({length: 24}, (_, i) => String(i));
  return (meta(x).hourly ? input("unit", "Billing unit", "Day", ["Day", "Hour"]) : "") +
    '<div class="two">' + input("starts", "Pickup date", "", "date", true) +
    input("ends", "Return date", "", "date", true) + "</div>" +
    (meta(x).hourly ? '<div id="hours" hidden><div class="two">' +
      input("pickup_hour", "Pickup hour · 0–23", "9", hours) +
      input("return_hour", "Return hour · 0–23", "12", hours) + "</div></div>" : "") +
    '<output aria-live="polite"></output>';
}
function calendarPanel(x, data, owner) {
  return '<section class="stack"><h3>Rental calendar</h3><small>Campus time · ' +
    esc(data.zone) + '. Daily rentals include both dates. Unavailable until the time shown.</small>' +
    (data.calendar.map(slot => row(tag(slot.begins.replace("T"," ") + " → " + slot.until_at.replace("T"," ")),
      owner && slot.block ? btn("freeDate:" + x.id + ":" + slot.block, "Remove block") : "")).join("") ||
      "<p>No dates reserved</p>") +
    (owner ? '<details><summary>Block dates</summary><form id="blackout" data-id="' +
      x.id + '">' + rentalDates(x) + submit("Block selected dates") + "</form></details>" : "") + "</section>";
}
function bindCalendar(x, data) {
  const form = sheet.querySelector("#bid, #blackout");
  if (!form) return;
  const fields = form.elements;
  for (const date of [fields.starts, fields.ends]) {
    date.min = data.server_day;
    date.max = x.expires;
  }
  const update = () => {
    const hourly = fields.unit?.value === "Hour";
    if (fields.unit) form.querySelector("#hours").hidden = !hourly;
    if (fields.price) {
      fields.price.readOnly = hourly || meta(x).pricing === "Fixed";
      if (hourly || fields.price.dataset.hourly) fields.price.value = hourly ? meta(x).hourly : x.price;
      fields.price.dataset.hourly = hourly ? "yes" : "";
    }
    const out = form.querySelector("output");
    const start = fields.starts.value, end = fields.ends.value;
    if (!start || !end) { out.textContent = "Select both dates"; return; }
    const ms = 3600000;
    const first = Date.parse(start) + (hourly ? fields.pickup_hour.value * ms : 0);
    const last = Date.parse(end) + (hourly ? fields.return_hour.value * ms : 24 * ms);
    const units = (last - first) / (hourly ? ms : 24 * ms);
    const conflict = data.calendar.some(s => first < Date.parse(s.until_at+"Z") && Date.parse(s.begins+"Z") < last);
    const error = units <= 0 ? "Return must follow pickup" : conflict ? "Dates unavailable" : "";
    form.querySelector('button[type="submit"],button.primary').disabled = !!error;
    out.textContent = error || (fields.price ? units + (hourly ? " h" : " days") +
      " · Total " + inr(units * fields.price.value) : "Available to block");
  };
  form.addEventListener("input", update);
  update();
}
forms.blackout = async (d, f) => {
  const id = +f.dataset.id;
  await action("blackout", {id, ...d});
  await actions.item(id);
};
actions.freeDate = async (id, block) => {
  await action("unblock_date", {id, block});
  await actions.item(id);
};

function rentalReturn(o) {
  const active = ["Borrowed", "Returning"].includes(o.stage);
  if (!active && o.stage !== "Completed") return "";
  return '<section class="stack">' +
    (o.dispute ? "<p>Dispute · " + esc(o.dispute) + "</p>" : "") +
    btn("evidence:" + o.id, "View condition photos", "camera") +
    (active ? '<details><summary>Add condition photo</summary><form id="proof" data-id="' +
      o.id + '"><p>Up to three photos each. Both participants retain access. Moderators can view them during an open dispute.</p>' +
      '<input aria-label="Condition photo" name="file" type="file" required accept="image/png,image/jpeg,image/webp">' +
      submit("Save photo") + "</form></details>" : "") +
    (active && !o.dispute ? '<details><summary>Report damage or open dispute</summary>' +
      '<form id="damage" data-id="' + o.id + '">' +
      input("body", "Describe the issue for moderators", "", "area", true) +
      "<p>Opening a dispute pauses return confirmation until a moderator resolves it.</p>" +
      submit("Open dispute") + "</form></details>" : "") + "</section>";
}
forms.proof = async (d, f) => {
  const data = new FormData(f);
  const id = f.dataset.id;
  await api("file/rental/proof/" + id, data);
  await actions.evidence(id);
};
forms.damage = (d, f) => updateOrder("damage", f.dataset.id, d);
actions.evidence = async id => {
  const photos = await api("proof/" + Number(id));
  modal("Return condition", (photos.map(p => '<figure><img width="100%" alt="Rental condition" src="/proof/' +
    Number(id) + '/' + p.id + '"><figcaption>' + esc(person(p.u).name) + " · " +
    stamp(p.stamp) + "</figcaption></figure>").join("") || empty("No photos uploaded")) +
    (orderById(id) ? btn("order:" + id, "Back to order") : ""));
};
