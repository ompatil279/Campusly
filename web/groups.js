function groupPanel(x,g,own,live) {
  const status=g.final?"Confirmed":x.state==="Closed"?"Cancelled":"Pending";
  return '<section class="stack">'+row(tag(status),tag(inr(g.price)+" each"),tag(inr(g.price*g.units)+" total"))+
    (meta(x).tiers||[]).map(([qty,price])=>tag(qty+"+ · "+inr(price))).join("")+
    g.orders.map(o=>row(tag(person(o.u).name),tag(o.qty+" × "+inr(g.price)),
      esc([o.size,o.colour,o.custom].filter(Boolean).join(" · ")))).join("")+
    (own ? row(btn("groupCSV:"+x.id,"Download CSV","download"),
      x.state==="Open" && g.units>=g.minimum ? btn("groupFinal:"+x.id+":"+g.units,"Finalize "+g.units+" units","","primary"):"") :
      !live ? "" : g.orders.length ? btn("groupLeave:"+x.id,"Withdraw order") :
      '<form id="groupOrder" class="stack" data-id="'+x.id+'">'+input("qty","Units","1","number")+
      input("size","Size")+input("colour","Colour")+input("custom","Custom name")+
      "<small>The organizer sees your choices. Price depends on final quantity. No payment is collected.</small>"+
      submit("Confirm order")+"</form>")+"</section>";
}
async function groupUpdate(op,id,data){
  await action(op,{id,...data});
  await sync();
  await actions.item(id);
}
forms.groupOrder=(d,f)=>groupUpdate("join",f.dataset.id,{...d,intent:"confirm"});
actions.groupLeave=id=>groupUpdate("join",id,{intent:"withdraw"});
actions.groupFinal=(id,units)=>groupUpdate("finalize_group",id,{units});
function downloadTable(rows,file){
  const cell=value=>{
    let s=String(value??"").replace(/[\r\n\t]/g," ");
    if(/^\s*[=+@-]/.test(s)) s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob(["\uFEFF",rows.map(r=>r.map(cell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"}));
  a.download=file;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
actions.groupCSV=async id=>{
  const {group_order:g}=await api("campus/"+id);
  downloadTable([["Member","Units","Size","Colour","Custom","Unit INR","Total INR","Final"],
    ...g.orders.map(o=>[person(o.u).name,o.qty,o.size,o.colour,o.custom,g.price,g.price*o.qty,g.final])],"orders.csv");
};
