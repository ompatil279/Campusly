// Keep proposal comparisons within the current private room.
function priceHistory() {
  const entries = [null, ...R.versions];
  return '<section class="card stack"><h3>Budget history</h3><ol class="price-log">' +
    entries.map((v, index) => '<li><small>' + (v ? "#" + v.id + " · " + esc(v.status) : "Original brief") +
      '</small><strong>' + money(termsOf(v)) + '</strong>' +
      (v ? btn("compareTerms:" + v.id + ":" + (entries[index-1]?.id || 0),
        "Compare #" + v.id, "columns-2", "link") : "") + "</li>").join("") +
    "</ol></section>";
}
actions.compareTerms = (id, base) => {
  const current = version(+id), before = version(+base);
  if (!current || (+base && !before)) throw Error("Reopen the proposal.");
  const was = termsOf(before), next = termsOf(current);
  const options = [null, ...R.versions.filter(v => v.id < current.id)];
  modal("Compare proposals", '<label>Compare #' + current.id +
    ' with<select id="baseline">' + options.map(v => '<option value="' + (v?.id || 0) +
    '" ' + (v === before || (!v && !before) ? "selected" : "") + '>' +
    (v ? "#" + v.id : "Original brief") + "</option>").join("") + "</select></label>" +
    '<div class="term-pair"><b>' + (before ? "#" + before.id : "Original brief") +
    "</b><b>#" + current.id + "</b></div>" +
    Object.entries(fields).filter(([k]) => was[k] || next[k]).map(([k,label]) => {
      const changed = String(was[k] ?? "") !== String(next[k] ?? "");
      return '<section class="term-diff' + (changed ? ' revised' : '') + '"><small>' + esc(label) +
        (changed ? " · Changed" : "") + '</small><div class="term-pair"><span>' +
        esc(was[k] || "—") + "</span><span>" + esc(next[k] || "—") + "</span></div></section>";
    }).join(""));
  $("#baseline").onchange = e => actions.compareTerms(id, e.target.value);
};
actions.previewTerms = id => {
  const v = version(+id);
  if (!v) throw Error("Reopen the proposal.");
  modal("Agreement preview · #" + v.id, row(tag(v.status), tag(money(termsOf(v)))) +
    [listing().owner, room().c].map(u => {
      const approval = R.approvals.find(a => a.v === v.id && a.u === u);
      return row(esc(person(u).name), tag(approval ? "Approved " + stamp(approval.stamp) : "No approval"));
    }).join("") + termsView(termsOf(v)) +
    (v.status === "Agreed" ? '<a download href="/pdf/agreement/' + v.id + '">Agreement PDF</a>' : ""));
};
function dealRoom() {
  const list = S.rooms.filter(x => !x.archived || x.id === rid);
  return '<div class="deal-room"><div class="stack deal-history">' +
    '<details class="card"><summary>Conversations · ' + list.length + '</summary>' +
    roomList(list) + "</details>" + priceHistory() + '</div><section class="stack deal-chat">' +
    chat() + '</section><section class="stack deal-terms">' + negotiation() + "</section></div>";
}
