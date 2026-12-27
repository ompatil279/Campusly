actions.editStore = async () => {
  const s = campus().store ? await api("stores/" + S.me.id) : {};
  modal("Store settings", '<form id="brand" class="stack">' +
    input("name", "Store name", s.name, "text", true) +
    input("description", "About the store", s.description, "area", true) +
    input("availability", "Pickup or working hours", s.availability, "text", true) +
    input("policies", "Returns and store policies", s.policies, "area", true) +
    ["cover", "logo"].map(slot => '<label>Store ' + slot +
      '<input type="file" name="' + slot + '" accept="image/png,image/jpeg,image/webp"></label>').join("") +
    "<p>Members can see your active products, rentals and services grouped by category. Leave images blank to keep existing ones.</p>" +
    submit("Publish store") + "</form>" +
    (s.name ? btn("removeStore", "Unpublish store") : ""));
};
forms.brand = async ({cover, logo, ...fields}) => {
  if ([logo, cover].some(image => image?.size > 5000000)) throw Error("Choose images under 5 MB.");
  await action("store", fields);
  let error;
  try {
    for (const [slot, file] of Object.entries({cover, logo})) {
      if (!file?.size) continue;
      const data = new FormData();
      data.append("file", file);
      await api("file/store/image/" + slot, data);
    }
  } catch (e) { error = e.message; }
  await sync();
  await actions.store(S.me.id);
  if (error) toast("Store saved. Image upload stopped. " + error);
};
actions.removeStore = async () => {
  if (!confirm("Delete your store profile, images and visit count? Listings stay available.")) return;
  await action("unpublish", {});
  await go("Profile");
};
actions.store = async (id) => {
  id = Number(id);
  const path = "stores/" + id, s = await api(path);
  const groups = new Map();
  for (const x of items()) {
    if (x.owner !== id || !available(x) || !["Service", "Sale", "Rental"].includes(x.kind)) continue;
    const key = x.kind === "Service" ? "Services" : x.kind + " · " + x.category;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(x);
  }
  const image = slot => s.images.includes(slot)
    ? '<img alt="" class="store-' + slot + '" src="/' + path + '/' + slot + '">' : "";
  modal(s.name, '<section class="storefront stack"><div class="store-banner">' +
    image("cover") + image("logo") + '</div><p>' + esc(s.description) + "</p>" +
    row(tag(s.availability), btn("member:" + id, person(id).name, "user")) +
    (id === S.me.id ? row(tag(s.visits + " member visits"), tag(s.completed + " completed orders"),
      btn("editStore", "Edit store", "pencil", "active")) : "") +
    ([...groups].map(([name, entries]) => '<section class="stack"><h3>' + esc(name) + "</h3>" +
      entries.map(x => btn("item:" + x.id, x.title + " · " + priceText(x), "arrow-up-right", "card")).join("") +
      "</section>").join("") || empty("No active listings")) +
    "<details><summary>Store policies</summary><p>" + esc(s.policies) + "</p></details>" +
    "<details><summary>Customer reviews</summary>" +
    (s.reviews.map(r => "<p><b>" + esc(r.title) + " · " + r.stars + "/5</b><br>" +
      esc(r.feedback || "") + "</p>").join("") || "<p>No reviews yet</p>") + "</details>" +
    '<details><summary>Share store with members</summary><p>' + esc(location.origin + "/#store-" + id) +
    '</p><img width="160" alt="Store QR code" src="/' + path + '/qr"></details></section>');
};
