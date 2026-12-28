function listingHelp() {
  return '<details><summary>Listing assistant</summary><p>Suggestions stay on this device unless you choose a provider action.</p>' +
    btn("localListing","Check listing and prices") +
    (S.ai ? row(btn("remoteDescription","Improve description"),btn("photoDraft","Draft from first photo")) :
      '<small> · Provider offline. Photo drafts and rewriting require a configured model.</small>') +
    '<div id="listingAdvice" class="copy" aria-live="polite"></div></details>';
}
actions.localListing = () => {
  const f = $("#publishItem"), d = Object.fromEntries(new FormData(f));
  const terms = (d.title + " " + d.description).toLowerCase();
  const keys = {Books:/book|textbook|novel|पुस्तक/, Calculators:/calculator|कैलकुलेटर/,
    Laptops:/laptop|macbook|लैपटॉप/, Bicycles:/bicycle|bike|cycle|साइकिल/};
  const category = Object.keys(keys).find(k=>keys[k].test(terms)) || d.category;
  const prices = items().filter(x=>available(x) && !owned(x) && x.kind===f.dataset.kind &&
    x.category===category && !x.auction && !meta(x).bundle && x.price).map(x=>x.price).sort((a,b)=>a-b);
  const mid = prices.length/2;
  const estimate = prices.length ? prices.length+" open listings · median asking price " +
    inr((prices[Math.floor(mid)]+prices[Math.ceil(mid)-1])/2) : "No comparable listings in this category.";
  $("#listingAdvice").textContent = "Suggested category · " + category + "\n" + estimate +
    "\nMention what is included, any defects, and where pickup is possible.";
};
actions.remoteDescription = async () => {
  const body = $("#publishItem [name=description]").value.trim();
  if (!body) throw Error("Write a description first");
  if (!await ask("Send only the description above to the configured AI provider? Confirm you have permission.","Send description")) return;
  const result = await api("suggest",{context:"Improve this listing without inventing details.\n"+body,consent:true});
  $("#listingAdvice").textContent = result.text;
};
actions.photoDraft = async () => {
  const file = $("#publishItem [name=images]").files[0];
  if (!file || file.size>5000000) throw Error("Choose a photo under 5 MB first");
  if (!await ask("Send a resized copy of "+file.name+" to the configured AI provider? Only share a photo you have permission to send.","Send photo")) return;
  const data = new FormData();
  data.append("file",file);
  const response = await fetch("/file/copilot/draft/photo",{method:"POST",headers:{"X-Pact":"1","X-Photo-Consent":"yes"},body:data});
  const result = await response.json();
  if (!response.ok) throw Error(result.detail || "Photo drafts unavailable");
  $("#listingAdvice").textContent = result.text;
};
actions.localAdvice = () => {
  const t = page==="Conversation" ? termsOf(last()) : null;
  const recommendations = [];
  if (t) {
    recommendations.push("Latest proposal · "+money(t)+" · due "+t.deadline);
    if (last()) recommendations.push("Status · "+last().status);
    for (const task of (t.deliverables || "").split(/[\n;,]+/).filter(Boolean))
      recommendations.push("Suggested task · Review "+task.trim());
  }
  const profile = JSON.parse(S.me.profile);
  const missing = ["skills","experience","portfolio","github"].filter(k=>!profile[k]);
  if (missing.length) recommendations.push("Portfolio · Consider adding "+missing.join(", "));
  const words = termsIn([profile.interests,profile.skills].join(" "));
  const matches = items().filter(x=>x.kind==="Opportunity" && available(x) &&
    words.some(w=>(x.title+" "+x.description+" "+x.category).toLowerCase().includes(w)));
  for (const x of matches.slice(0,4)) recommendations.push("Skill or interest match · "+x.title);
  $("#localAdvice").textContent = recommendations.join("\n") || "No profile or opportunity suggestions yet.";
};
