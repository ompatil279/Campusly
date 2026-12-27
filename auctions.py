"""All mutations run under the caller's BEGIN IMMEDIATE transaction."""
from datetime import date


def create(q, i, d, price, stamp, amount, valid):
    valid(d["kind"] == "Sale" and not d.get("bundle"), "Auction a single sale item")
    minutes = amount(d.get("auction_minutes"))
    valid(minutes <= 10080, "Auctions last up to seven days")
    deadline = stamp + minutes * 60
    valid(date.fromtimestamp(deadline).isoformat() <= d["expires"], "Extend listing expiry")
    increment = amount(d.get("increment"))
    reserve = amount(d.get("reserve") or price, price)
    q("INSERT INTO auctions(l,opening,increment,reserve,deadline) VALUES(?,?,?,?,?)",
      (i, price, increment, reserve, deadline))


def info(q, i, u):
    sale = q("SELECT * FROM auctions WHERE l=?", (i,)).fetchone()
    if sale:
        sale["history"] = q(
            "SELECT id,price,stamp,u=? mine FROM bids WHERE l=? ORDER BY price DESC LIMIT 50",
            (u, i)).fetchall()
    return sale


def bid(q, sale, d, u, stamp, amount, valid):
    valid(sale["status"] == "Live" and stamp < sale["deadline"], "Bidding ended", 409)
    top = next(iter(sale["history"]), None)
    valid(amount(d.get("version"), 0) == (top["id"] if top else 0),
          "Bids changed. Reopen the item.", 409)
    valid(not top or not top["mine"], "You already lead", 409)
    floor = top["price"] + sale["increment"] if top else sale["opening"]
    price = amount(d.get("price"), floor)
    i = sale["l"]
    q("INSERT INTO bids(l,u,price,stamp) VALUES(?,?,?,?)", (i, u, price, stamp))
    q("UPDATE listings SET price=? WHERE id=?", (price, i))
    q("INSERT INTO prices VALUES(?,?,?)", (i, price, stamp))


def settle(q, stamp, blocked, notify):
    recipients = set()
    due = q("""SELECT a.*,l.owner,l.hidden,l.title,s.suspended FROM auctions a
               JOIN listings l ON l.id=a.l JOIN users s ON s.id=l.owner
               WHERE a.status='Live' AND a.deadline<=?""", (stamp,)).fetchall()
    for sale in due:
        i, owner = sale["l"], sale["owner"]
        top = q("""SELECT b.u,b.price,s.suspended FROM bids b JOIN users s ON s.id=b.u
                   WHERE l=? ORDER BY price DESC LIMIT 1""", (i,)).fetchone()
        result = "No bids" if not top else "Reserve not met"
        if top and top["price"] >= sale["reserve"]:
            if (sale["hidden"] or sale["suspended"] or top["suspended"]
                    or blocked(q, owner, top["u"])):
                result = "Cancelled"
            else:
                result = "Awaiting seller"
                q("""INSERT INTO deals(l,u,price,note,starts,ends,stamp)
                     VALUES(?,?,?,'Winning bid','','',?)""", (i, top["u"], top["price"], stamp))
                notify(q, [top["u"]], None, "You won · " + sale["title"] + " · Awaiting seller")
                recipients.add(top["u"])
        notify(q, [owner], None, result + " · " + sale["title"])
        recipients.add(owner)
        q("UPDATE auctions SET status=? WHERE l=?", (result, i))
        state = result if result == "Awaiting seller" else "Closed"
        q("UPDATE listings SET state=? WHERE id=?", (state, i))
        q("DELETE FROM previews WHERE listing=?", (i,))
    return recipients
