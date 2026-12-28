const totalOf=(rows,key)=>rows.reduce((v,r)=>v+Number(r[key]),0);
const avgOf=(rows,key)=>rows.length?(totalOf(rows,key)/rows.length).toFixed(1):"—";
const dayUTC=t=>new Date(1000*t).toISOString().slice(0,10);
function bars(values) {
  const sorted=[...values].sort((a,b)=>b[1]-a[1]);
  return sorted.map(([name,v])=>row(tag(name),"<progress aria-label='"+esc(name)+"' max='"+Math.max(sorted[0][1],1)+"' value='"+v+"'></progress>",tag(v))).join("");
}
function activityChart(orders){
  if(!orders.length) return empty("No offers in this period.");
  const days=new Map();
  orders.forEach(o=>{
    const day=dayUTC(o.stamp);
    if(!days.has(day)) days.set(day,[]);
    days.get(day).push(o);
  });
  const series=[...days].sort(([a],[b])=>a.localeCompare(b)).slice(-28);
  const max=Math.max(...series.map(([,list])=>list.length));
  const points=series.map(([,list],i)=>[10+i*280/Math.max(series.length-1,1),78-list.length*68/max]);
  return "<small>Offers per active day · latest 28 active days, UTC</small>"+
    '<svg viewBox="0 0 300 85" role="img" aria-label="Daily offer counts" width="100%">'+
    '<polyline fill="none" stroke="var(--accent)" stroke-width="2" points="'+points.join(" ")+'"/>'+
    points.map(([x,y],i)=>'<circle cx="'+x+'" cy="'+y+'" r="4" fill="var(--accent)"><title>'+
      series[i][0]+" · "+series[i][1].length+"</title></circle>").join("")+"</svg>"+
    series.map(([date,list])=>"<details><summary>"+date+" · "+list.length+"</summary>"+
      list.map(o=>btn("order:"+o.id,o.title+" · "+o.stage,"arrow-up-right")).join("")+"</details>").join("");
}
function offerCalendar(orders){
  if(!orders.length) return "";
  const end=Math.floor(orders[0].stamp/86400);
  const counts=new Map();
  for(const x of orders){
    const day=Math.floor(x.stamp/86400);
    counts.set(day,(counts.get(day)||0)+1);
  }
  return "<small>28 days through "+dayUTC(end*86400)+" · darker means more offers</small>"+
    '<div class="offer-calendar">'+Array.from({length:28},(_,i)=>{
      const n=end-27+i, count=counts.get(n)||0, date=dayUTC(n*86400);
      return '<span data-level="'+Math.min(3,count)+'" title="'+date+" · "+count+' offers">'+date.slice(-2)+"</span>";
    }).join("")+"</div>";
}
actions.insights=async(from="",to="")=>{
  if(from && to && from>to) throw Error("Check the date range");
  const data=await api("insights");
  const within=t=>(!from || dayUTC(t)>=from) && (!to || dayUTC(t)<=to);
  const orders=data.orders.filter(x=>within(x.stamp));
  const sellers=orders.filter(x=>x.selling), buyers=orders.filter(x=>!x.selling);
  const sales=sellers.filter(x=>x.kind==="Sale"), done=sales.filter(x=>x.stage==="Completed");
  const replies=sellers.filter(x=>x.reply!=null).map(x=>({hours:x.reply/3600}));
  const categories=new Map(),skills=new Map();
  for(const x of buyers.filter(x=>x.stage==="Completed" && x.demo_amount==null))
    categories.set(x.category,(categories.get(x.category)||0)+x.price);
  for(const role of S.roles.filter(x=>!x.closed))
    for(const word of new Set(role.skills.toLowerCase().split(",").map(x=>x.trim()).filter(Boolean)))
      skills.set(word,(skills.get(word)||0)+1);
  const completed=data.work.filter(x=>x.finished && within(x.finished)).map(x=>({...x,days:(x.finished-x.agreed)/86400}));
  const proposals=data.proposals.filter(x=>within(x.created));
  modal("My insights",'<div class="stack"><form id="insightRange" class="stack">'+
    input("from","From",from,"date")+input("to","Through",to,"date")+submit("Apply dates")+"</form>"+
    "<small>UTC dates filter offers and proposals by creation, projects by completion. Values record agreements and handoffs. No payment is inferred.</small>"+
    "<h3>Selling</h3>"+info({"Offers received":String(sellers.length),"Completed sales":String(done.length),
      "Sale offers completed":sales.length?(100*done.length/sales.length).toFixed(1)+"%":"—",
      "Completed sale value":inr(totalOf(done,"price")),"Mean first reply · hours":avgOf(replies,"hours")})+
    "<h3>Buying</h3>"+info({"Purchase offers":String(buyers.length),"Rental requests":String(buyers.filter(x=>x.kind==="Rental").length),
      "Demo checkout value":inr(totalOf(buyers,"demo_amount"))})+
    "<small>Completed orders by category · INR, excluding demo checkout</small>"+bars(categories)+
    offerCalendar(orders)+activityChart(orders)+btn("insightExport:"+from+":"+to,"Export orders","download")+
    "<h3>Contributing</h3>"+info({"Proposal versions":String(proposals.length),
      "Agreed versions":String(proposals.filter(x=>x.status==="Agreed").length),"Completed projects":String(completed.length),
      "Mean days from agreement":avgOf(completed,"days")})+
    completed.map(x=>row(tag(x.title),tag("Budget · "+x.amount+" "+x.currency),esc(x.review))).join("")+
    "<h3>Current watchlist</h3>"+tag(items().filter(x=>x.saved).length+" saved")+
    data.watch.map(x=>btn("item:"+x.id,x.title+" · "+inr(x.target))).join("")+
    "<h3>Product reach · all time</h3><small>Unique viewers and interested members per item</small>"+
    data.products.map(x=>row(btn("item:"+x.id,x.title),tag(x.views+" views"),tag(x.interested+" interested"))).join("")+
    "<h3>Skills in open roles</h3>"+bars(skills)+"</div>");
};
forms.insightRange=d=>actions.insights(d.from,d.to);
actions.insightExport=async(from,to)=>{
  const {orders}=await api("insights");
  downloadTable([["UTC date","Role","Title","Kind","Stage","Offer INR","Demo INR"],
    ...orders.filter(o=>(!from || dayUTC(o.stamp)>=from) && (!to || dayUTC(o.stamp)<=to))
      .map(o=>[dayUTC(o.stamp),o.selling?"Seller":"Buyer",o.title,o.kind,o.stage,o.price,o.demo_amount])],"activity.csv");
};
