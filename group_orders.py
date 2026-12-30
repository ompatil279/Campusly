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


def summary(q,a,u):
    if a["kind"]!="Group buy":
        return None
    i=a["id"]
    meta=json.loads(a["details"])
    units=q("SELECT coalesce(sum(qty),0) n FROM interests WHERE l=? AND kind='join'",(i,)).fetchone()["n"]
    price=a["price"]
    for n,rate in meta.get("tiers",[]):
        if units>=n:
            price=rate
    batch=q("SELECT * FROM group_batches WHERE l=?",(i,)).fetchone()
    orders=q("""SELECT t.u,t.qty,c.size,c.colour,c.custom FROM interests t
        LEFT JOIN group_choices c ON t.l=c.l AND t.u=c.u
        WHERE t.kind='join' AND t.l=? AND (? OR t.u=?) ORDER BY t.u""",(i,u==a["owner"],u)).fetchall()
    return dict(units=units,price=batch["unit_price"] if batch else price,final=bool(batch),orders=orders,
                minimum=int(meta.get("minimum",meta["target"])))


def finalize(q,a,u,d,valid,amount,alert):
    s=summary(q,a,u)
    valid(s["minimum"]<=s["units"]==amount(d.get("units")) and not s["final"],
          "Check the quantity and minimum again",409)
    q("INSERT INTO group_batches VALUES(?,?,?)",(a["id"],s["units"],s["price"]))
    q("UPDATE listings SET state='Closed' WHERE id=?",(a["id"],))
    for order in s["orders"]:
        alert(order["u"],"Group order confirmed · "+a["title"]+" · INR "+str(s["price"]*order["qty"]))
