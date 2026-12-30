"""Persist one match per recipient and listing. Use campus local time for digests."""
import json
import re
from datetime import datetime,timedelta

SKIP=set("find me a an show someone who knows and for paying".split())
LIMIT=re.compile(r"(below|above|under|over|<|>)\s*₹?\s*([\d,]+)")


def matches(settings,item):
    hay=" ".join(item[k] for k in ("title","description","category","kind","details")).casefold()
    for query in json.loads(settings).get("searches",[]):
        query=query.casefold().strip()
        limit=LIMIT.search(query)
        words=set(LIMIT.sub("",query,count=1).split())-SKIP
        if limit:
            value=limit[2].replace(",","")
            if not value:
                continue
            if limit[1] in ("under","below","<"):
                if item["price"]>=int(value):
                    continue
            elif item["price"]<=int(value):
                continue
        if (limit or words) and all(word in hay for word in words):
            return True
    return False


def delivery(pref,stamp):
    clock=datetime.fromtimestamp(stamp)
    if pref["frequency"] in ("Daily","Weekly"):
        days=1 if pref["frequency"]=="Daily" else 7-clock.weekday()
        clock=(clock+timedelta(days=days)).replace(hour=8,minute=0,second=0)
    start,end=pref["start"],pref["finish"]
    if start is not None and (clock.hour-start)%24 < (end-start)%24:
        clock=(clock+timedelta(hours=(end-clock.hour)%24)).replace(minute=0,second=0)
    return int(clock.timestamp())


def enqueue(q,i,stamp,blocked):
    item=q("SELECT * FROM listings WHERE id=?",(i,)).fetchone()
    if json.loads(item["details"]).get("private"):
        return
    for p in q("""SELECT c.u,c.settings,a.start,a.finish,coalesce(a.frequency,'Instant') frequency
           FROM campus_preferences c LEFT JOIN alert_settings a ON a.u=c.u
           WHERE c.u!=? AND json_array_length(c.settings,'$.searches')>0""",(item["owner"],)).fetchall():
        if p["frequency"]!="Off" and matches(p["settings"],item) and not blocked(q,p["u"],item["owner"]):
            q("INSERT OR IGNORE INTO search_hits(u,l,due) VALUES(?,?,?)",(p["u"],i,delivery(p,stamp)))


def flush(q,stamp,blocked):
    groups={}
    for item in q("""SELECT h.u,h.l,c.settings,l.*,s.suspended FROM search_hits h JOIN listings l ON l.id=h.l
                     JOIN users s ON s.id=l.owner JOIN campus_preferences c ON c.u=h.u
                     WHERE h.event IS NULL AND h.due<=? ORDER BY h.due LIMIT 500""",(stamp,)).fetchall():
        u=item["u"]
        if (item["hidden"] or item["suspended"] or item["state"]!="Open" or
            item["expires"]<datetime.fromtimestamp(stamp).date().isoformat() or
            blocked(q,u,item["owner"]) or not matches(item["settings"],item)):
            q("DELETE FROM search_hits WHERE u=? AND l=?",(u,item["l"]))
        else:
            groups.setdefault(u,[]).append(item["l"])
    for u,ids in groups.items():
        event=q("INSERT INTO events(u,body,created) VALUES(?,?,?)",
                (u,f"Saved searches · {len(ids)} new listing"+("s" if len(ids)>1 else ""),stamp)).lastrowid
        for i in ids:
            q("UPDATE search_hits SET event=? WHERE u=? AND l=?",(event,u,i))
    return set(groups)
