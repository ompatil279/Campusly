function batchQuote(base, tiers, quantity, others, target) {
  const total = quantity + others;
  const price = tiers.reduce((rate,[at,cost]) => total >= at ? cost : rate, base);
  const next = tiers.find(([at]) => total < at);
  return {price, subtotal:price*quantity, remaining:target-total, next, total};
}

function variantRow(line = {}) {
  return `<fieldset class="variant">
    <legend>Variant</legend>
    ${input("qty","Units",line.qty ?? 1,"number",true)}
    ${input("size","Size",line.size)}
    ${input("colour","Colour",line.colour)}
    ${input("custom","Custom name",line.custom)}
    ${btn("removeVariant","Remove","","plain")}
  </fieldset>`;
}

function groupQuote(form) {
  const x = listingById(+form.dataset.id);
  const fields = [...form.querySelectorAll(".variant")];
  fields.forEach((field,index) => {
    field.querySelector("legend").textContent = "Variant "+(index+1);
    const remove = field.querySelector("button");
    remove.dataset.act = "removeVariant:"+index;
    remove.disabled = fields.length === 1;
  });
  const qty = fields.reduce((sum,f) => sum + Number(f.querySelector("[name=qty]").value),0);
  const {tiers=[],target} = meta(x);
  const q = batchQuote(x.price, tiers, qty, +form.dataset.others, +target);
  const invalid = !Number.isSafeInteger(qty) || qty <= 0 || q.remaining < 0;
  form.querySelector('[data-act="addVariant"]').disabled = fields.length >= 12 || q.remaining <= 0;
  form.querySelector("button:not([type=button])").disabled = invalid;
  form.querySelector("output").textContent = invalid ?
    (q.remaining < 0 ? "Over capacity by "+(-q.remaining)+" units" : "Check your quantities") :
    `${qty} × ${inr(q.price)} = ${inr(q.subtotal)} · ${q.remaining} left` +
    (q.next ? ` · ${q.next[0]-q.total} more to reach ${inr(q.next[1])} each` : "");
}

function variantEditor(x,g) {
  const existing = g.orders.length > 0;
  const others = g.units - g.orders.reduce((n,o) => n+o.qty,0);
  if (!existing && others >= +meta(x).target) return "<p>All units claimed</p>";
  return `<form id="groupOrder" data-id="${x.id}" data-others="${others}"
       data-revision="${g.revision}" data-intent="${existing ? "edit" : "confirm"}">
    <h3>${existing ? "Edit your order" : "Build your order"}</h3>
    <div class="stack variants">${existing ? g.orders.map(variantRow).join("") : variantRow()}</div>
    ${btn("addVariant","Add variant","plus","active")}
    <output aria-live="polite"></output>
    <small>Only you and the organizer see your choices. Prices depend on final volume. No payment is collected.</small>
    ${submit(existing ? "Update order" : "Confirm order")}
    ${existing ? btn("groupLeave:"+x.id+":"+g.revision,"Withdraw order") : ""}
  </form>`;
}

function productionList(lines) {
  const totals = new Map();
  for (const o of lines) {
    const key = JSON.stringify([o.size,o.colour]);
    totals.set(key,(totals.get(key)||0)+o.qty);
  }
  return `<details class="production"><summary>Production quantities · ${totals.size} combinations</summary>
    ${[...totals].sort((a,b) => b[1]-a[1]).map(([key,qty]) => {
      const [size,colour] = JSON.parse(key);
      return row(tag(qty+" ×"),esc(size||"Any size")+" · "+esc(colour||"Any colour"));
    }).join("")}</details>`;
}

function groupPanel(x,g,own,live) {
  const stage = g.final ? "Confirmed" : x.state==="Closed" ? "Cancelled" : "Pending";
  const target = Number(meta(x).target);
  const count = status => g.orders.reduce((n,o) => n+(o.stage===status ? o.qty : 0),0);
  const lines = g.orders.map(o => {
    const advance = (state,label) => btn(`batchStep:${x.id}:${o.id}:${state}`,label,"","active");
    const control = !g.final ? "" :
      own && o.stage==="Queued" ? advance("Packed","Mark packed") :
      !own && o.stage==="Packed" ? advance("Collected","Confirm receipt") : "";
    return `<article class="batch-line"><div>
      <strong>${esc(person(o.u).name)} · ${o.qty} × ${inr(g.price)}</strong>
      <div>${esc([o.size,o.colour,o.custom].filter(Boolean).join(" · ") || "Standard")}</div></div>
      ${g.final ? tag(o.stage) : ""}${control}</article>`;
  }).join("");
  const tiers = (meta(x).tiers||[]).map(([qty,price]) =>
    `<span class="${qty<=g.units ? "reached" : ""}">${qty}+ · ${inr(price)}</span>`).join("");
  return `<section class="stack batch" aria-label="Group order">
    <div class="batch-banner">
      <div><small>GROUP BUY · ${g.minimum} MINIMUM</small>
        <h3>${g.units} of ${target} units</h3><span>${stage}</span></div>
      <div><strong>${inr(g.price)} each</strong><div>${inr(g.units*g.price)} total</div></div>
      <progress aria-label="Batch capacity" value="${g.units}" max="${target}"></progress>
      <div class="batch-tiers">${tiers}</div>
    </div>
    ${own && g.orders.length ? productionList(g.orders) : ""}
    ${g.final ? row(...["Queued","Packed","Collected"].map(s => tag(count(s)+" "+s.toLowerCase()))) : ""}
    ${lines}
    ${own ? row(btn("groupCSV:"+x.id,"Download CSV","download"),
      x.state==="Open" && g.units>=g.minimum ?
        btn(`groupFinal:${x.id}:${g.units}:${g.revision}`,"Finalize "+g.units+" units","","primary"):"") :
        live && !g.final ? variantEditor(x,g) : ""}
    </section>`;
}

async function groupUpdate(op,id,data){
  await action(op,{id,...data});
  await sync();
  await actions.item(id);
  document.querySelector("#sheet .batch")?.scrollIntoView({block:"start"});
}

document.addEventListener("input",e=>{
  if (e.target.form?.id==="groupOrder") groupQuote(e.target.form);
});
actions.addVariant = () => {
  const form = $("#groupOrder");
  const list = form.querySelector(".variants");
  if (list.children.length >= 12) return;
  list.insertAdjacentHTML("beforeend",variantRow());
  groupQuote(form);
  list.lastElementChild.querySelector("input").focus();
};
actions.removeVariant = index => {
  const form = $("#groupOrder");
  const fields = form.querySelectorAll(".variant");
  if (fields.length>1) fields[Number(index)].remove();
  groupQuote(form);
};
forms.groupOrder = (_,f) => {
  const lines = [...f.querySelectorAll(".variant")].map(field =>
    Object.fromEntries([...field.querySelectorAll("input")].map(el => [el.name,el.value])));
  return groupUpdate("join",f.dataset.id,{lines,revision:+f.dataset.revision,intent:f.dataset.intent});
};
actions.groupLeave = (id,revision) => groupUpdate("join",id,{intent:"withdraw",revision:+revision});
actions.groupFinal = (id,units,revision) => groupUpdate("finalize_group",id,{units,revision:+revision});
actions.batchStep = async (id,line,stage) => {
  if (stage==="Collected" && !await ask("Have you received all units of this variant?","Yes, received")) return;
  await groupUpdate("fulfill_group",id,{line,stage});
};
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
  downloadTable([["Member","Units","Size","Colour","Custom","Unit INR","Total INR","Final","Status"],
    ...g.orders.map(o=>[person(o.u).name,o.qty,o.size,o.colour,o.custom,g.price,g.price*o.qty,g.final,g.final ? o.stage : "Pending"])],"orders.csv");
};
