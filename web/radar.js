actions.radar = () => modal("Campus Radar",
  '<form id="radarFeed" class="stack">' +
  input("feed","Show","Following",["Following","Events","Popular","Urgent","Saved","All"]) +
  input("department","Department") + input("category","Category") +
  submit("Explore") + "</form>");

forms.radarFeed = ({feed,department,category}) => {
  const matches = (v,t) => (v || "").toLowerCase().includes(t.trim().toLowerCase());
  const results = items().filter(x => onCampus(x.owner) && available(x) &&
    matches(JSON.parse(person(x.owner).profile || "{}").department,department) &&
    matches(x.category,category) &&
    ({Following:campus().following.includes(x.owner), Events:meta(x).event_date,
      Popular:x.likes+x.joined, Urgent:meta(x).urgent==="Urgent", Saved:x.saved, All:true})[feed]);
  if (feed==="Popular") results.sort((a,b)=>b.likes+b.joined-a.likes-a.joined);
  if (feed==="Events") results.sort((a,b)=>meta(a).event_date.localeCompare(meta(b).event_date));
  modal(feed,btn("radar","Change filters","sliders-horizontal") +
    results.map(x=>row(btn("item:"+x.id,x.title,"arrow-up-right","active"),
      tag(meta(x).event_date || x.category || x.kind))).join("") +
    (results.length ? "" : empty("No matches in the current feed.")));
};

function radarDetail(x,d,own,live) {
  const {poll,event_date} = meta(x);
  if (poll) return '<section class="stack"><h3>Poll</h3>'+poll.map((option,i)=>{
    const vote=d.votes.find(v=>v.choice===i);
    const label=option+" · "+(vote?.n || 0);
    return live ? btn("radarAct:vote:"+x.id+":"+i,label,vote?.mine?"check":"",vote?.mine?"primary":"active") : tag(label);
  }).join("")+"</section>";
  if (!event_date) return "";
  const registered=d.registrations[0], started=event_date<=d.server_day;
  return '<section class="stack">'+row(tag(event_date),btn("eventFile:"+x.id,"Add to calendar","calendar"))+
    (own ? "<b>Registered · "+d.registrations.length+"</b>"+d.registrations.map(r=>
      row(tag(person(r.u).name),r.attended?tag("Attended"):started?
        btn("radarAct:attend:"+x.id+":"+r.u,"Confirm attendance","check"):"")).join("") :
      registered ? registered.attended ? tag("Attendance confirmed") :
        btn("radarAct:leave_event:"+x.id,"Cancel registration") :
        live ? btn("radarAct:register_event:"+x.id,"Register for event","calendar","primary"):"")+"</section>";
}
actions.radarAct = async (name,id,value) => {
  await action(name,{id,choice:value,member:value});
  await actions.item(id);
};
actions.eventFile = id => {
  const x=listingById(id);
  const title=x.title.replace(/[\\;,]/g,c=>"\\"+c).replace(/[\r\n]+/g," ");
  const stamp=new Date().toISOString().replace(/[-:]/g,"").split(".")[0]+"Z";
  const data=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Campusly//Radar//EN",
    "BEGIN:VEVENT","UID:event-"+id+"@"+location.hostname,"DTSTAMP:"+stamp,
    "DTSTART;VALUE=DATE:"+meta(x).event_date.replaceAll("-",""),"SUMMARY:"+title,
    "END:VEVENT","END:VCALENDAR",""].join("\r\n");
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([data],{type:"text/calendar"}));
  a.download="event.ics";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
};
