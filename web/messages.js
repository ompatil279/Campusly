// Drafts and retry tokens stay in this tab's memory, scoped to a member and room.
const messageDrafts = new Map(), failedSends = new Map();
const conversationKey = () => S.me.id + "/" + rid;
document.addEventListener("input", e => {
  if (page !== "Conversation" || !e.target.matches("#message input")) return;
  const key = conversationKey();
  if (e.target.value) messageDrafts.set(key, e.target.value);
  else messageDrafts.delete(key);
  const failed = failedSends.get(key);
  const retry = failed && failed.body === e.target.value;
  $("#message button.primary").textContent = retry ? "Retry send" : "Send";
});
function composerValue() {
  return messageDrafts.get(conversationKey()) || "";
}
async function sendProjectMessage(d) {
  const key = conversationKey(), previous = failedSends.get(key);
  const pending = previous && previous.body === d.body && previous.reply === (reply || null)
    ? previous : {body:d.body, r:rid, reply:reply || null,
      nonce:Array.from(crypto.getRandomValues(new Uint32Array(4)), x => x.toString(16).padStart(8,"0")).join("")};
  try {
    const ack = await act("message", pending);
    if (!ack.message) throw Error("No acknowledgement");
  } catch (e) {
    failedSends.set(key, pending);
    if (S && page === "Conversation" && key === conversationKey())
      $("#message button.primary").textContent = "Retry send";
    throw e;
  }
  failedSends.delete(key);
  if (messageDrafts.get(key) === d.body) messageDrafts.delete(key);
  reply = 0;
  await sync();
}
actions.earlier = async () => {
  const first = R.messages[0].id, key = conversationKey();
  const older = await api("room/" + rid + "?before=" + first);
  if (page !== "Conversation" || key !== conversationKey() || R.messages[0].id !== first) return;
  R.messages = older.messages.concat(R.messages);
  R.more = older.more;
  render();
  $(".chat").scrollTop = 0;
};

let inboxView = "All", inboxFolder = "";
function filteredInbox() {
  const tabs = ["All","Unread","Requests","Marketplace","Projects","Services","Teams","Archived"];
  const folders = [...new Set(S.rooms.map(x=>x.folder).filter(Boolean))];
  const rows = S.rooms.filter(x => inboxFolder ? x.folder === inboxFolder :
    inboxView === "Archived" ? x.archived : !x.archived &&
     (["All","Projects"].includes(inboxView) || (inboxView === "Unread" && x.unread) ||
      (inboxView === "Requests" && x.request))).map(roomLink);
  if (!inboxFolder) {
    for (const o of campus().deals) {
      if (inboxView === "All" || inboxView === (o.kind === "Service" ? "Services" : "Marketplace"))
        rows.push(orderLink(o));
    }
    if (["All","Teams"].includes(inboxView))
      rows.push(...S.groups.map(g=>btn("go:Team:"+g.r,g.title,"users","card")));
  }
  return row(title("Inbox"),btn("privacyStatus",S.quiet ? "Show online status" : "Hide online status")) +
    '<div class="tabs">' + tabs.map(t=>btn("inboxView:"+t,t,"",!inboxFolder && t===inboxView ? "active" : "plain")).join("") +
    folders.map((f,i)=>btn("inboxFolder:"+i,f,"folder",inboxFolder===f ? "active" : "plain")).join("") +
    '</div><input id="filterInbox" type="search" aria-label="Search conversations" placeholder="Search conversations">' +
    '<section class="stack" id="conversations">' + (rows.join("") || empty("No conversations here yet.")) + "</section>";
}
document.addEventListener("input", e => {
  if (e.target.id !== "filterInbox") return;
  for (const row of document.querySelectorAll("#conversations button"))
    row.hidden = !row.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase());
});
actions.inboxView = tab => { inboxView = tab; inboxFolder = ""; render(); };
actions.inboxFolder = i => {
  inboxFolder = [...new Set(S.rooms.map(x=>x.folder).filter(Boolean))][+i];
  render();
};
actions.privacyStatus = async () => {
  await act("quiet",{hide:!S.quiet});
  await sync();
};
actions.fileRoom = () => modal("Conversation folder",
  '<form id="fileRoom">' + input("folder","Folder name · blank to remove",room().folder || "") +
  submit("Save folder") + "</form>");
forms.fileRoom = async d => {
  await act("folder",{r:rid,folder:d.folder});
  sheet.close();
  await sync();
};
function chatControls() {
  return (room().request ? row(tag("Message request"),btn("chat:allow_chat","Accept conversation","check")) : "") +
    '<details><summary>Conversation tools</summary>' +
    row(btn("chat:mute",room().muted ? "Unmute" : "Mute alerts"),
      btn("fileRoom","Move to folder"),btn("report:"+other(room()),"Report spam")) +
    "<p>Stars are private. Pins are shared.</p>" +
    R.highlights.map(m=>'<div class="line">' + row(m.pin ? tag("Pinned") : "",
      m.starred ? btn("chat:star:"+m.id,"Remove star") : "") +
      '<p class="copy">' + esc(m.body) + "</p></div>").join("") + "</details>";
}

function roomAttachments() {
  const images = R.files.filter(f => /\.(png|jpe?g)$/i.test(f.name));
  return (images.length ? '<div class="gallery">' +
    images.map(f => '<button type="button" class="plain" data-act="roomPhoto:' + f.id +
      '"><img loading="lazy" src="/download/' + f.id + '" alt="Preview ' + esc(f.name) + '"></button>').join("") +
      "</div>" : "") +
    R.files.map(f => row(files([f]),
      /\.txt$/i.test(f.name) ? btn("roomText:" + f.id, "Read " + f.name) :
      /\.(mp4|webm)$/i.test(f.name) ? '<audio controls preload="none" src="/download/' + f.id +
        '" aria-label="' + esc(f.name) + '"></audio>' : "")).join("");
}
actions.roomPhoto = id => {
  const all = R.files.filter(f => /\.(png|jpe?g)$/i.test(f.name));
  const index = all.findIndex(f => f.id === +id);
  if (index < 0) return;
  modal(all[index].name, '<img class="room-preview" src="/download/' + all[index].id +
    '" alt="Shared image">' + row(
      all.length > 1 ? btn("roomPhoto:" + all[(index+all.length-1)%all.length].id,"Previous photo") : "",
      tag((index+1) + " / " + all.length),
      all.length > 1 ? btn("roomPhoto:" + all[(index+1)%all.length].id,"Next photo") : ""));
};
actions.roomText = async id => {
  const file = R.files.find(f => f.id === +id && /\.txt$/i.test(f.name));
  if (!file) return;
  const response = await fetch("/download/" + file.id);
  if (!response.ok) throw Error("Attachment unavailable");
  const content = await response.text();
  modal(file.name, '<div class="copy">' + esc(content.slice(0,8000)) + "</div>" +
    (content.length > 8000 ? "<small>Showing the first 8,000 characters.</small>" : "") + files([file]));
};
