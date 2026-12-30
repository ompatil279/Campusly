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

actions.pickupSchedule = async () => {
  const meetings = await api("pickups");
  const cards = meetings.map(m => {
    const label = m.status === "Agreed" ? "Confirmed" :
      m.needs_reply ? "Needs your reply" : "Waiting for reply";
    const when = new Date(m.meeting).toLocaleString("en-IN", {
      weekday: "short", day: "numeric", month: "short", year: "numeric",
      hour: "numeric", minute: "2-digit"
    });
    return '<article class="card stack">' +
      row(tag(label), '<time datetime="' + esc(m.meeting) + '">' + esc(when) + '</time>') +
      '<strong>' + esc(m.title) + '</strong><span>' + esc(m.place) + '</span>' +
      btn("order:" + m.id, m.needs_reply ? "Review proposal" : "Open order", "package", "active") +
      (m.status === "Agreed" ? pickupDownload(m.id, m.version) : "") +
      '</article>';
  });
  modal("Pickup schedule", cards.length ?
    '<small>Active orders · All times are campus local.</small>' + cards.join("") :
    empty("No pickups planned. Open a reserved order to suggest a meeting."));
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
