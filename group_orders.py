"""Use the existing join quantities for both the feed and group orders."""
import json


def configure(meta,d,amount,valid,text):
    cap=amount(meta["target"],2)
    meta["minimum"]=amount(d.get("minimum") or cap,2)
    valid(meta["minimum"]<=cap,"Minimum exceeds capacity")
    tiers=[]
    previous=amount(d.get("price"))
    for line in text(d,"tiers",300,True).splitlines():
        parts=line.split(":")
        valid(len(parts)==2,"Use quantity:price per line")
        units,rate=(amount(v.strip()) for v in parts)
        valid((tiers[-1][0] if tiers else 1)<units<=cap and rate<previous,
              "Increase quantities and reduce prices at each tier")
        tiers.append([units,rate])
        previous=rate
    meta["tiers"]=tiers


def revision(q, listing):
    return q("SELECT revision,require_version FROM group_revisions WHERE l=?",
             (listing,)).fetchone() or {"revision": 0, "require_version": 0}


def check_version(q, listing, data, valid):
    current = revision(q, listing)
    if current["require_version"] or "revision" in data or "lines" in data:
        value = data.get("revision")
        valid(type(value) is int and value == current["revision"],
              "The batch changed. Reopen the listing and review your order.", 409)


def units(q, listing):
    return q("SELECT coalesce(sum(qty),0) n FROM interests WHERE l=? AND kind='join'",
             (listing,)).fetchone()["n"]


def update(q, a, u, data, amount, text, valid, alert):
    """Validate a complete replacement before releasing this buyer's previous units."""
    key = a["id"]
    check_version(q, key, data, valid)
    prior = q("SELECT qty FROM interests WHERE l=? AND u=? AND kind='join'", (key,u)).fetchone()
    intent = data.get("intent", "withdraw" if prior else "confirm")
    valid(intent in (("withdraw","edit") if prior else ("confirm",)), "Refresh your order", 409)
    lines = []
    if intent != "withdraw":
        raw = data.get("lines", [data])
        valid(isinstance(raw, list) and 1 <= len(raw) <= 12, "Choose 1 to 12 variants")
        for line in raw:
            valid(isinstance(line, dict), "Invalid variant")
            lines.append((key, u, amount(line.get("qty", 1)), text(line,"size",30,True),
                          text(line,"colour",30,True), text(line,"custom",60,True)))
        total = sum(row[2] for row in lines)
        remaining = int(json.loads(a["details"])["target"]) - units(q,key)
        valid(total <= remaining + (prior["qty"] if prior else 0), "Quantity exceeds remaining target")
    q("DELETE FROM group_lines WHERE l=? AND u=?", (key,u))
    q("DELETE FROM interests WHERE l=? AND u=? AND kind='join'", (key,u))
    if lines:
        q("INSERT INTO interests VALUES(?,?,'join',?)", (key,u,total))
        for line in lines:
            q("INSERT INTO group_lines(l,u,qty,size,colour,custom) VALUES(?,?,?,?,?,?)", line)
    q("""INSERT INTO group_revisions VALUES(?,1,?)
         ON CONFLICT(l) DO UPDATE SET revision=revision+1,
         require_version=max(require_version,excluded.require_version)""",
      (key, int("lines" in data or intent == "edit")))
    label = {"confirm":"New participant", "withdraw":"Order withdrawn", "edit":"Order updated"}
    alert(a["owner"], label[intent] + " · " + a["title"])


def summary(q,a,u):
    if a["kind"] != "Group buy":
        return None
    key = a["id"]
    meta = json.loads(a["details"])
    count = units(q,key)
    price = a["price"]
    for n,rate in meta.get("tiers",[]):
        if count >= n:
            price = rate
    batch = q("SELECT * FROM group_batches WHERE l=?", (key,)).fetchone()
    scope = "" if u == a["owner"] else " AND u=?"
    params = (key,) if not scope else (key,u)
    orders = q("SELECT id,u,qty,size,colour,custom,stage FROM group_lines WHERE l=?" +
               scope + " ORDER BY u,id", params).fetchall()
    return dict(units=count, price=batch["unit_price"] if batch else price,
                final=bool(batch), orders=orders, revision=revision(q,key)["revision"],
                minimum=int(meta.get("minimum",meta["target"])))


def finalize(q,a,u,d,valid,amount,alert):
    check_version(q, a["id"], d, valid)
    s = summary(q,a,u)
    valid(s["minimum"] <= s["units"] == amount(d.get("units")) and not s["final"],
          "Check the quantity and minimum again",409)
    q("INSERT INTO group_batches VALUES(?,?,?)",(a["id"],s["units"],s["price"]))
    q("UPDATE listings SET state='Closed' WHERE id=?",(a["id"],))
    totals = {}
    for order in s["orders"]:
        buyer = order["u"]
        totals[buyer] = totals.get(buyer,0) + order["qty"]
    for buyer, qty in totals.items():
        alert(buyer, "Group order confirmed · "+a["title"]+" · INR "+str(s["price"]*qty))


def advance(q, a, u, data, valid, amount, alert):
    # A stage can move only once, by the party responsible for that step.
    line = q("""SELECT g.id,g.u FROM group_lines g JOIN group_batches b ON g.l=b.l
                WHERE g.l=? AND g.id=?""", (a["id"],amount(data.get("line")))).fetchone()
    valid(line, "Finalized order required", 409)
    stage = data.get("stage")
    valid(stage in ("Packed","Collected"), "Unknown stage")
    pack = stage == "Packed"
    valid(u == (a["owner"] if pack else line["u"]), "Access denied", 403)
    changed = q("UPDATE group_lines SET stage=? WHERE id=? AND stage=?",
                (stage,line["id"],"Queued" if pack else "Packed"))
    valid(changed.rowcount, "Refresh the order to see its current stage", 409)
    alert(line["u"] if pack else a["owner"], stage+" · "+a["title"])
