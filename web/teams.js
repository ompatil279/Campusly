const teamActivities = ["Hackathon","Startup","Research","College club","Competition","Open source","Independent"];
actions.recruit = () => modal("Open a role", '<form id="recruit">' +
  input("activity","Team type","Hackathon",teamActivities) +
  input("title","Role","","text",true) + input("seats","Positions",1,"number",true) +
  input("skills","Skills · separate with commas","","text",true) +
  input("hours","Availability or meeting times","","text",true) +
  "<small>Role details are visible to members. Accepted applicants can see team notes, group chat and meetings.</small>" +
  submit("Publish role") + "</form>");
async function roleChange(action,d) {
  await api("roles/"+action,d);
  sheet.close();
  await sync();
}
forms.recruit = d => roleChange("create",{...d,r:rid});
actions.rolePitch = (action,role,candidate) => modal(action==="invite" ? "Invite member" : "Apply for role",
  '<form id="rolePitch" data-id="'+role+'" data-user="'+(candidate || "")+'" data-kind="'+action+'">' +
  input("pitch","Skills and availability","","area",true) + submit(action==="invite" ? "Send invitation" : "Send application") + "</form>");
forms.rolePitch = (d,f) => roleChange(f.dataset.kind,{...d,role:f.dataset.id,candidate:f.dataset.user});
actions.roleDecision = async (action,role,candidate) => {
  if (action==="accept" && !await ask("Join this member to the team with access to all team chat, meetings and notes?","Accept role")) return;
  if (action==="close" && !await ask("Close this role and all pending applications?","Close role")) return;
  await roleChange(action,{role,candidate});
};
function fitFor(role,member) {
  const p = JSON.parse(member.profile), lower = s=>(s||"").toLowerCase();
  const skills = role.skills.split(",").map(s=>s.trim()).filter(Boolean);
  const words = lower(role.title+" "+role.skills+" "+role.activity+" "+role.hours).split(/[^\p{L}\d+#]+/u).filter(w=>w.length>2);
  const hits = skills.filter(s=>lower(p.skills).includes(lower(s)));
  const reasons = ["experience","portfolio","interests","preferences"].filter(k=>words.some(w=>lower(p[k]).includes(w)));
  const times = lower(role.hours).split(/[^a-z0-9]+/).filter(w=>w.length>2);
  if (times.some(t=>lower(p.preferences).includes(t))) reasons.push("availability overlap");
  if (p.availability==="Available") reasons.push("available");
  return {member, reasons:[...hits,...reasons],missing:skills.filter(s=>!hits.includes(s)),
    availability:p.availability || "Availability unknown",score:hits.length*2+reasons.length};
}
function fitText(f) {
  return "<p>" + esc(f.availability) + " · " +
    (f.reasons.length ? "Matches " + esc(f.reasons.join(", ")) : "No matching profile terms") +
    (f.missing.length ? " · Not listed " + esc(f.missing.join(", ")) : "") + "</p>";
}
function roleCard(role) {
  const own = role.owner===S.me.id, open = !role.closed && role.filled<role.seats;
  const decision = (a,label,u) => btn("roleDecision:"+a+":"+role.id+":"+(u||""),label,"","active");
  let controls = "";
  if (own) {
    controls = role.applicants.map(a=>'<div class="line">' +
      row(btn("member:"+a.u,person(a.u).name),tag(a.status)) + "<p>"+esc(a.pitch)+"</p>" +
      fitText(fitFor(role,person(a.u))) +
      (a.status==="Applied" ? row(decision("accept","Accept application",a.u),decision("decline","Decline",a.u)) :
       a.status==="Invited" ? decision("withdraw","Withdraw invitation",a.u) : "") + "</div>").join("");
    if (open && page==="Team") {
      const candidates = S.people.filter(p=>!R.members.includes(p.id) && S.collaborators.some(c=>c.id===p.id) &&
        !role.applicants.some(a=>a.u===p.id && !["Withdrawn","Left"].includes(a.status)))
        .map(p=>fitFor(role,p)).sort((a,b)=>b.score-a.score);
      controls += "<details><summary>Find candidates</summary>" +
        candidates.map(f=>row(esc(f.member.name),btn("rolePitch:invite:"+role.id+":"+f.member.id,"Invite"))+
          fitText(f)).join("") + "</details>";
    }
    if (!role.closed) controls += decision("close","Close role");
  } else if (open && !role.workspace) {
    controls = fitText(fitFor(role,S.me)) + (role.mine==="Invited" ?
      row(decision("accept","Accept invitation"),decision("decline","Decline invitation")) :
      role.mine==="Applied" ? decision("withdraw","Withdraw application") :
      !role.mine || ["Left","Withdrawn"].includes(role.mine) ? btn("rolePitch:apply:"+role.id,"Apply for role","","primary") : "");
  }
  return '<article class="card stack">' + row(tag(role.activity),tag(role.closed ? "Closed" : role.filled+" / "+role.seats+" filled"),
    role.mine && !(role.closed && role.mine==="Closed") ? tag(role.mine) : "") + "<h3>"+esc(role.title)+"</h3><p>"+esc(role.skills)+" · "+esc(role.hours)+"</p>" +
    controls + (role.workspace && page!=="Team" ? btn("go:Team:"+role.workspace,"Open team workspace") : "") + "</article>";
}
function roleBoard(team) {
  const roles = S.roles.filter(x=>team ? x.workspace===rid : !x.closed || x.mine || x.owner===S.me.id);
  return row(title("Team builder"), team && R.creator===S.me.id && ["In progress","Revision requested"].includes(R.state) ?
    btn("recruit","Open a role","plus","primary") : "") +
    (roles.map(roleCard).join("") || empty("No open roles. Creators can recruit from an active team workspace."));
}
