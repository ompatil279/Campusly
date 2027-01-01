// Preserve chronological indices when ranking so ballots stay attached to times.
function rankedTimes(p, now = Date.now() / 1000) {
  return p.slots.map((start, index) => {
    const count = value => Object.values(p.votes).filter(a => a[index] === value).length;
    const reason = start <= now ? "Past" : p.busy.includes(start) ? "Calendar conflict" : "";
    return {start, index, reason, yes: count("yes"), maybe: count("maybe")};
  }).sort((a,b) => Boolean(a.reason) - Boolean(b.reason) ||
    b.yes - a.yes || b.maybe - a.maybe || a.start - b.start);
}

const pollTime = s => new Date(s * 1000).toLocaleString(undefined, {
  weekday:"short", month:"short", day:"numeric", hour:"numeric", minute:"2-digit"
});
const pollLabels = {yes:"Available", maybe:"Maybe", no:"Busy"};
const pollZone = () => esc(Intl.DateTimeFormat().resolvedOptions().timeZone);

function meetingBoard() {
  const open = R.polls || [];
  const writable = !["Closed","Disputed"].includes(R.state);
  if (!writable && !open.length) return "";
  return `<section class="mp" aria-label="Meeting planner">
    <div class="mp-head"><div><small>TEAM CALENDAR · ${pollZone()}</small>
    <h2>Find a time together</h2>
    <p>${open.length ? "Ranked by availability, then maybe votes, then earliest start."
      : "Suggest up to six times. Compare replies and book the best fit."}</p></div>
    ${writable && open.length < 8 ? btn("newPoll","Propose times","calendar") : ""}</div>
    ${open.map(p => pollCard(p,writable)).join("")}</section>`;
}

function pollCard(p,writable) {
  const total = R.members.length, answered = Object.keys(p.votes).length;
  const manage = writable && [R.creator,p.author].includes(S.me.id);
  const times = rankedTimes(p);
  const rows = times.map(({start,index,yes,maybe,reason},i) => {
    const best = !i && !reason && yes > 0;
    const available = yes * 100 / total, unsure = maybe * 100 / total;
    return `<div class="mp-slot ${best ? "mp-best" : ""}">
      <div><small>${reason || (best ? "Best fit" : "Option " + (index+1))}</small>
      <strong>${esc(pollTime(start))}</strong></div>
      <div><span>${yes}/${total} available · ${maybe} maybe</span>
      <div class="mp-bar"><i style="width:${available}%"></i><i style="width:${unsure}%"></i></div></div>
      ${manage && yes && !reason ? btn("finishPoll:"+p.id+":"+start+":"+p.revision+":"+R.members.join(","),
        "Book","","active") : ""}</div>`;
  }).join("");
  const roster = R.members.map(id => `<tr><th scope="row">${esc(person(id).name)}</th>
    ${times.map(t => `<td>${pollLabels[p.votes[id]?.[t.index]] || "Pending"}</td>`).join("")}</tr>`).join("");
  return `<article><div class="row between"><div><small>${p.minutes} MIN · ${answered}/${total} REPLIED</small>
    <h3>${esc(p.subject)}</h3></div>
    ${writable ? btn("pollReply:"+p.id,p.votes[S.me.id] ? "Edit availability" : "Vote on times","","primary") : ""}
    </div>${rows}
    <details><summary>Compare member replies</summary>
    <div class="mp-scroll" tabindex="0"><table><thead><tr><th>Member</th>
    ${times.map(t => "<th>"+esc(pollTime(t.start))+"</th>").join("")}</tr></thead>
    <tbody>${roster}</tbody></table></div></details>
    ${manage ? btn("finishPoll:"+p.id+":0:"+p.revision+":"+R.members.join(","),"Cancel poll") : ""}
    </article>`;
}

actions.newPoll = () => modal("Propose times", `<form id="proposeTimes" data-room="${rid}">
  ${input("subject","Meeting title and location","","text",true)}
  ${input("minutes","Minutes",30,"number",true)}
  <p>Choose two or more starts in ${pollZone()}. The poll expires at the last start.</p>
  ${[1,2,3,4,5,6].map(n => input("slot"+n,"Option "+n,"","datetime-local",n<=2)).join("")}
  ${submit("Ask the team")}</form>`);

forms.proposeTimes = (d,f) => saveTeam(f,"poll",{
  subject:d.subject, minutes:Number(d.minutes),
  slots:[1,2,3,4,5,6].map(n => d["slot"+n]).filter(Boolean).map(s => Date.parse(s)/1000)
});

actions.pollReply = id => {
  const p = R.polls.find(x => x.id === Number(id));
  if (!p) throw Error("Poll closed. Refresh the team.");
  const prior = p.votes[S.me.id] || null;
  modal(p.subject, `<form id="availabilityVote" data-room="${rid}" data-id="${p.id}"
    data-count="${p.slots.length}" data-previous="${esc(JSON.stringify(prior))}">
    <p>Replies are visible to your team. Times in ${pollZone()} · ${p.minutes} min</p>
    ${p.slots.map((s,i) => {
      const reason = s*1000 <= Date.now() ? "Past" : p.busy.includes(s) ? "Calendar conflict" : "";
      if (reason) return `<p>${esc(pollTime(s))} · ${reason}</p>
        <input type="hidden" name="a${i}" value="${prior?.[i] || "no"}">`;
      return `<fieldset class="mp-options"><legend>${esc(pollTime(s))}</legend>
        ${Object.entries(pollLabels).map(([key,label]) => `<label>
        <input type="radio" required name="a${i}" value="${key}" ${prior?.[i] === key ? "checked" : ""}>
        <span>${label}</span></label>`).join("")}</fieldset>`;
    }).join("")}${submit("Save availability")}</form>`);
};
forms.availabilityVote = (d,f) => saveTeam(f,"vote",{
  id:Number(f.dataset.id), previous:JSON.parse(f.dataset.previous),
  answers:Array.from({length:Number(f.dataset.count)},(_,i) => d["a"+i])
});

actions.finishPoll = async (id,start,revision,roster) => {
  const room = rid, starts = Number(start);
  const prompt = starts ? "Book "+pollTime(starts)+" and notify the team?" :
    "Cancel this poll and delete all replies?";
  if (!await ask(prompt, starts ? "Book meeting" : "Cancel poll")) return;
  await api("team/"+room+"/"+(starts ? "bookPoll" : "closePoll"), {
    id:Number(id), starts, revision:Number(revision), members:roster.split(",").map(Number)
  });
  await sync();
};
