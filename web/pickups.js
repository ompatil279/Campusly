function pickupPanel(o,owner){
  if (!["Booked","Reserved"].includes(o.stage) || o.kind==="Service") return "";
  const p=o.pickup, editable=!o.seller_ok && !o.buyer_ok;
  const form=(id,html,label)=>'<form class="stack" id="'+id+'" data-id="'+o.id+'" data-version="'+(p?.version ?? "")+'">'+html+submit(label)+'</form>';
  const control=(op,label)=>btn("pickupAction:"+op+":"+o.id+":"+p.version,label,"","active");
  return '<section class="stack">'+
    (p ? info({Meeting:p.meeting.replace("T"," "),Place:p.place,Status:p.status})+
      (p.status==="Agreed" ? pickupDownload(o.id, p.version) : "")+
      (p.status==="Proposed" && p.proposed!==S.me.id ? control("agree","Agree to meeting"):"")+
      (p.status==="Agreed" && !o.seller_ok ? owner ?
        form("handover",input("code","Buyer’s one-time code"),"Confirm with code") :
        row(p.code?tag("Code · "+p.code):"",control("issue_code","Generate 10-minute code"))+
        "<small>Share the code in person only when you receive the item.</small>":""):"")+
    (editable ? '<details><summary>'+(p?"Reschedule":"Plan a pickup")+'</summary>'+
      form("meetingPlan",input("place","Public meeting spot",p?.place)+
        input("meeting","Campus local time",p?.meeting,"datetime-local"),"Suggest meeting")+
      (p && p.status!=="Failed"?form("pickupFailure",input("reason","What happened?"),"Report failed pickup"):"")+
      "</details>":"")+"</section>";
}
actions.pickupAction=(op,id,version)=>updateOrder(op,id,{version});
forms.meetingPlan=(d,f)=>updateOrder("meet",f.dataset.id,d);
forms.handover=(d,f)=>updateOrder("confirm",f.dataset.id,d);
forms.pickupFailure=(d,f)=>updateOrder("failed_pickup",f.dataset.id,{...d,version:Number(f.dataset.version)});

// Campus wall-clock values have no offset. UTC arithmetic keeps them independent
// of the browser's timezone, including when two meetings span midnight.
function pickupGaps(meetings) {
  const ordered = meetings.map(m => ({
    id: m.id, time: Date.parse(m.meeting + ":00Z")
  })).sort((a,b) => a.time - b.time);
  const gaps = new Map();
  for (let i = 1; i < ordered.length; i++) {
    const a = ordered[i-1], b = ordered[i];
    const minutes = (b.time - a.time) / 60000;
    for (const id of [a.id,b.id]) gaps.set(id, Math.min(minutes, gaps.get(id) ?? Infinity));
  }
  return gaps;
}

function pickupTimeline(meetings) {
  if (!meetings.length) return empty("No pickups planned. Open a reserved order to suggest a meeting.");
  const gaps = pickupGaps(meetings);
  let previous = "";
  const cards = meetings.map(m => {
    const day = m.meeting.slice(0,10);
    const date = new Date(day).toLocaleDateString("en-IN", {
      weekday:"long", day:"numeric", month:"long", year:"numeric", timeZone:"UTC"
    });
    const heading = previous === day ? "" : '<h3 data-pickup-date="' + esc(day) + '">' + esc(date) + '</h3>';
    previous = day;
    const state = m.status === "Agreed" ? "confirmed" : m.needs_reply ? "reply" : "waiting";
    const label = {confirmed:"Confirmed",reply:"Needs your reply",waiting:"Waiting for reply"}[state];
    const gap = gaps.get(m.id);
    const warning = gap === 0 ? "Same time as another pickup" : gap + " min from another pickup";
    return heading + `<article class="pickup-entry" data-day="${esc(day)}" data-status="${state}"
      data-gap="${gap ?? ""}">
      <time datetime="${esc(m.meeting)}">${esc(m.meeting.slice(11,16))}</time>
      <div class="pickup-body"><small>${label}</small><strong>${esc(m.title)}</strong>
        <span class="pickup-place">${icon("map-pin")}${esc(m.place)}</span>
        <b class="pickup-gap" hidden>${gap === undefined ? "" : warning}</b>
        ${btn("order:" + m.id, m.needs_reply ? "Review proposal" : "Open order", "package", "active")}
        ${state === "confirmed" ? pickupDownload(m.id, m.version) : ""}
      </div></article>`;
  }).join("");
  return `<section id="pickupAgenda" class="stack">
    <div class="pickup-header"><small>CAMPUS LOCAL TIME</small>
      <div class="pickup-totals">${[["All",meetings.length],["Confirmed",meetings.filter(m=>m.status==="Agreed").length],
        ["To review",meetings.filter(m=>m.needs_reply).length]].map(([label,count]) =>
          `<span><b>${count}</b>${label}</span>`).join("")}</div></div>
    <input type="search" aria-label="Search pickups" placeholder="Find an item or meeting spot" id="pickupQuery">
    <div class="pickup-controls"><label>Show<select id="pickupState">
      <option value="all">All pickups</option><option value="reply">Review proposals</option>
      <option value="confirmed">Confirmed pickups</option><option value="waiting">Awaiting replies</option>
      <option value="close">Close together</option></select></label>
      <label>Time buffer<select id="pickupBuffer"><option value="15">15 min</option>
      <option value="30" selected>30 min</option><option value="60">60 min</option></select></label></div>
    <small>Warnings include proposals and meetings hidden by filters. They flag start times less than the buffer apart.</small>
    <small role="status" id="pickupCount"></small>${cards}</section>`;
}

function updatePickupAgenda(root) {
  const words = root.querySelector("#pickupQuery").value.trim().toLowerCase().split(/\s+/);
  const buffer = Number(root.querySelector("#pickupBuffer").value);
  const state = root.querySelector("#pickupState").value;
  const days = new Set();
  let count = 0, tight = 0;
  for (const card of root.querySelectorAll(".pickup-entry")) {
    const {gap, status, day} = card.dataset;
    const close = gap !== "" && Number(gap) < buffer;
    card.querySelector(".pickup-gap").hidden = !close;
    const text = [card.querySelector("strong").textContent, card.querySelector(".pickup-place").textContent]
      .join(" ").toLowerCase();
    card.hidden = !(state === "all" || status === state || (state === "close" && close)) ||
      !words.every(word => text.includes(word));
    if (!card.hidden) {
      days.add(day);
      count++;
      if (close) tight++;
    }
  }
  for (const h of root.querySelectorAll("[data-pickup-date]")) h.hidden = !days.has(h.dataset.pickupDate);
  root.querySelector("#pickupCount").textContent = count ?
    count + (count === 1 ? " pickup" : " pickups") + " shown · " + tight + " close together" :
    "No matching pickups. Try another search or filter.";
}

actions.pickupSchedule = async () => {
  const member = S.me.id;
  const meetings = await api("pickups");
  if (S?.me?.id !== member) return;
  modal("Pickup schedule", pickupTimeline(meetings));
  const root = $("#pickupAgenda");
  if (!root) return;
  updatePickupAgenda(root);
  root.addEventListener("input", e => {
    if (["pickupQuery","pickupState","pickupBuffer"].includes(e.target.id)) updatePickupAgenda(root);
  });
};

function pickupDownload(id, version) {
  return '<label>Calendar reminder<select id="pickupReminder' + id + '">' +
    '<option value="0">No reminder</option><option value="15">15 minutes before</option>' +
    '<option value="30">30 minutes before</option><option value="60">1 hour before</option>' +
    '</select></label>' +
    btn("pickupCalendar:" + id + ":" + version, "Add to calendar", "calendar") +
    "<small>Campus local time. Download again if the meeting changes.</small>";
}

actions.pickupCalendar = async (id, version) => {
  const reminder = $("#pickupReminder" + id).value;
  const params = new URLSearchParams({version, reminder});
  const response = await fetch("/pickups/" + id + ".ics?" + params);
  if (!response.ok) throw new Error("Pickup unavailable. Reopen the schedule for the latest time.");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await response.blob());
  link.download = "pickup-" + id + ".ics";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
};
