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
