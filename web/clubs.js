actions.clubs = async () => {
  const clubs=await api("clubs");
  modal("Campus clubs",btn("clubRequest","Request a club profile","plus","primary")+
    clubs.map(c=>{
      const own=c.owner===S.me.id;
      const control=(op,label,id="")=>btn("clubChange:"+c.id+":"+op+":"+id,label,"","active");
      return '<section class="card stack"><h3>'+esc(c.name)+"</h3>"+
        row(tag(person(c.owner).name),tag(c.active?"Approved":"Awaiting review"))+
        "<p>"+esc(c.about)+"</p><small>Committee · "+esc(c.committee)+"</small>"+
        (S.me.admin && !own ? control(c.active?"revoke":"approve",c.active?"Revoke approval":"Approve club"):"")+
        (c.active ? (own ?
          row(btn("clubPublish:"+c.id+":Post","Announce","megaphone"),
              btn("clubPublish:"+c.id+":Opportunity","Create event","calendar"),
              btn("clubDoc:"+c.id,"Manage document","file"))+
          c.members.map(m=>row(tag(person(m.u).name+" · "+m.role),
            m.accepted?tag("Accepted"):control("accept","Accept",m.u),control("remove","Remove",m.u))).join("") :
          c.role ? row(tag(c.role+(c.accepted?"":" · Pending")),control("leave","Leave or withdraw")) :
          row(control("apply","Join","Member"),control("apply","Volunteer","Volunteer"))) +
          (c.document?'<a target="_blank" rel="noopener noreferrer" href="'+esc(c.document)+'">Member document ↗</a>':"")+
          c.posts.map(listingById).filter(Boolean).map(x=>btn("item:"+x.id,x.title,"arrow-up-right")).join("") : "")+
          "</section>";
    }).join(""));
};
actions.clubChange=async(id,op,value)=>{
  await api("clubs/"+op,{id,member:value,role:value});
  await actions.clubs();
};
actions.clubPublish=(id,kind)=>{
  actions.newItem(kind);
  const club=document.createElement("input");
  Object.assign(club,{type:"hidden",name:"club",value:id});
  $("#publishItem").append(club);
  if(kind==="Opportunity") $("#publishItem [name=event_date]").required=true;
};
actions.clubRequest=()=>modal("Request a club profile",'<form id="requestClub" class="stack">'+
  input("name","Club name")+input("about","Mission and recruitment","", "area")+
  input("committee","Public committee roles")+
  "<small>A moderator reviews your request before publication.</small>"+submit("Request review")+"</form>");
actions.clubDoc=id=>modal("Member document",'<form id="clubFile" class="stack" data-id="'+id+'">'+
  input("link","HTTPS link · leave blank to remove","","url")+
  "<small>Set access permissions at the document host too.</small>"+submit("Save link")+"</form>");
forms.clubFile=async(d,f)=>{
  await api("clubs/document",{id:f.dataset.id,...d});
  await actions.clubs();
};
forms.requestClub=async d=>{
  await api("clubs/request",d);
  await actions.clubs();
};
