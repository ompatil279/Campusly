const passportSections = {
  About: ["headline","bio","achievements","availability","photo"],
  Education: ["college","department","year","graduation","education"],
  Skills: ["skills","interests","experience","certifications","preferences"],
  Links: ["github","portfolio","linkedin"], Records: [], Reviews: []
};
actions.passportSettings = () => {
  const prefs = S.passport;
  modal("Passport privacy",'<form id="visibility"><p>Choose what members can see in your profile and Passport. Your display name stays visible. Hiding a section does not remove published listings.</p>' +
    input("layout","Lead section",prefs.layout,Object.keys(passportSections)) +
    Object.keys(passportSections).map(section=> input(section,section,
      prefs.hidden.includes(section) ? "Private" : "Members",["Members","Private"])).join("") +
    "<small>Records include public project credits, verified badges, completed deal and community post counts.</small>" +
    submit("Save visibility") + "</form>");
};
forms.visibility = async d => {
  await api("passport/settings",{layout:d.layout,hidden:Object.keys(passportSections).filter(k=>d[k]==="Private")});
  await sync();
  await actions.passport(S.me.id);
};
function profileValue(key, value) {
  if (key === "photo") return "";
  if (key === "github" && /^https:\/\/github\.com\/[A-Za-z0-9_.\/-]+$/i.test(value))
    return '<a href="' + esc(value) + '" target="_blank" rel="noopener noreferrer">GitHub profile ↗</a>';
  return '<div class="line"><small>' + esc(key.toUpperCase()) + '</small><div class="copy">' + esc(value) + "</div></div>";
}
actions.passport = async id => {
  id = Number(id);
  const data = await api("passport/"+id), p = data.profile;
  const own = id === S.me.id;
  const link = location.origin + "/#passport-" + id;
  const sections = [data.layout,...Object.keys(passportSections).filter(k=>k!==data.layout)];
  const section = name => {
    let content = passportSections[name].filter(k=>p[k]).map(k=>profileValue(k,p[k])).join("");
    if (name==="Records" && data.credits) {
      content = row(tag(data.deals+" completed deals"),tag(data.posts+" community posts")) +
        (data.badges.length ? "<h4>Verified milestones</h4>" + row(...data.badges.map(tag)) : "") +
        data.credits.map(c=>'<div class="card">' + esc(c.title) + " · " + esc(c.role) + "</div>").join("");
    }
    if (name==="Reviews") content = (data.reviews || []).map(r=>'<p class="copy">'+esc(r)+'</p>').join("");
    return content ? '<section class="stack"><h3>'+name+"</h3>"+content+"</section>" : "";
  };
  modal("Campusly Passport",'<div class="stack">' +
    row(/^https:\/\//.test(p.photo) ? '<img class="avatar" alt="" referrerpolicy="no-referrer" src="'+esc(p.photo)+'">' : "",
      title(data.name),tag(data.verified ? "Account verified" : "Account unverified"),
      p.college ? tag("College unverified") : "") +
    (own ? row(tag(data.visits+" member visits"),btn("passportSettings","Passport privacy","lock","active"),
      '<a class="btn" download href="/passport/'+id+'?format=export">Export profile JSON</a>') : "") +
    sections.map(section).join("") +
    '<a class="btn" href="/passport/'+id+'?format=pdf" download>Download portfolio PDF</a>' +
    '<details><summary>Share with members</summary><p class="copy">'+esc(link)+'</p>' +
    '<img alt="Passport QR code" width="180" src="/passport/'+id+'?format=qr"></details></div>');
};
