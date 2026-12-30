"""Rank available counterparts without sending author attributes to the browser."""
import re
import json
from datetime import date


def matches(q,a,u,blocked):
    targets={"Wanted":("Sale","Rental"),"Lost":("Found",),"Found":("Lost",)}
    if a["kind"] not in targets or a["owner"]!=u:
        return []
    def words(row):
        return set(re.findall(r"\w{3,}",(row["title"]+" "+row["description"]).casefold()))-{
            "the","for","lost","found","wanted","need","with","and","item","this"}
    terms=words(a)
    kinds=targets[a["kind"]]
    if json.loads(a["details"]).get("rent_only"):
        kinds=("Rental",)
    results=[]
    for row in q("""SELECT l.* FROM listings l JOIN users s ON s.id=l.owner
          WHERE NOT s.suspended AND NOT hidden AND owner!=? AND state='Open' AND expires>=?
          AND kind IN (?,?) ORDER BY l.id DESC LIMIT 500""",(u,date.today().isoformat(),kinds[0],kinds[-1])).fetchall():
        if a["price"] and row["price"]>a["price"]:
            continue
        shared=terms & words(row)
        if shared and not blocked(q,u,row["owner"]):
            results.append((len(shared),row["category"]==a["category"],row["id"]))
    return [i for _,_,i in sorted(results,reverse=True)[:6]]
