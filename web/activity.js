const alertTopics=[
  ["Messages",/message/i],["Offers",/offer|proposal/i],["Rentals",/rental|booking|return/i],
  ["Teams",/team|role|meeting/i],["Community",/club|comment|registration|attendance/i],
  ["Opportunities",/opportunity|internship/i],["Account",/account|verification/i],
  ["Orders",/order|price|handoff|pickup|reserved|auction|completed/i]
];
function alertTopic(x){
  if(x.hits) return "Saved searches";
  return alertTopics.find(([,pattern])=>pattern.test(x.body))?.[0] || (x.r?"Projects":"System");
}
views.Notifications=()=>{
  const groups=new Map();
  for(const x of S.events){
    const category=alertTopic(x);
    if(!groups.has(category)) groups.set(category,[]);
    groups.get(category).push(x);
  }
  const pref=S.alerts||{};
  return row(title("Notifications"),btn("seen","Mark all read","check-check"))+
    '<details><summary>Saved search alerts</summary><form id="alertPrefs" class="stack">'+
    input("frequency","In-app delivery",pref.frequency,["Instant","Daily","Weekly","Off"])+
    "<small>Daily at 08:00 or Mondays at 08:00 campus time. Leave both quiet hours blank to disable them.</small>"+
    input("start","Quiet from · 0–23",pref.start??"","number")+
    input("finish","Resume at · 0–23",pref.finish??"","number")+submit("Save alerts")+"</form></details>"+
    (Array.from(groups,([name,list])=>'<section class="stack"><h3>'+esc(name)+"</h3>"+
      list.map(x=>btn(x.hits?"openHits:"+x.id:x.r?"go:Conversation:"+x.r:
        "go:"+({Community:"Community",Messages:"Messages",Opportunities:"Opportunities",
          Account:"Profile",Teams:"Workspace",Projects:"Explore"}[name]||"Orders"),
        x.body+" · "+stamp(x.created),x.seen?"check":"bell",x.seen?"card":"active")).join("")+"</section>").join("")||
      empty("You’re up to date."));
};
actions.openHits=id=>{
  const hits=S.events.find(x=>x.id===+id)?.hits;
  const results=(hits||"").split(",").map(listingById).filter(x=>x && available(x));
  modal("Search matches",results.map(x=>btn("item:"+x.id,x.title,"arrow-up-right","active")).join("")||
    empty("These listings are no longer available."));
};
forms.alertPrefs=async d=>{
  await action("alerts",d);
  await sync();
  toast("Alerts saved");
};
