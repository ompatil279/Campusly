"""Campus exchange. Mutations and inventory transitions share the server transaction."""
import auctions, rentals, packages, channels

import io, json, re
from datetime import date
from urllib.parse import urlparse
from fastapi import Request, UploadFile, HTTPException
from fastapi.responses import Response
from PIL import Image, ImageOps
import qrcode
import activity, discovery, group_orders, pickups, matching

TRADE = {
    "Sale",
    "Wanted",
    "Rental",
    "Exchange",
    "Service",
    "Lost",
    "Found",
    "Skill swap",
}
KINDS = TRADE | {"Opportunity", "Post", "Group buy", "Team"}


def valid(ok, message="Invalid request", code=422):
    if not ok:
        raise HTTPException(code, message)


def allow(ok):
    valid(ok, "Access denied", 403)


def text(d, k, n=200, optional=False):
    x = d.get(k, "")
    valid(isinstance(x, str) and len(x) <= n and (optional or x.strip()), "Check " + k)
    return x.strip()


def amount(x, minimum=1):
    valid(
        re.fullmatch("[0-9]{1,8}", str(x)) and int(x) >= minimum,
        "Use a whole number within range",
    )
    return int(x)


def day(value):
    try:
        result = date.fromisoformat(value)
    except (ValueError, TypeError):
        raise HTTPException(422, "Select a valid date")
    valid(result >= date.today(), "Choose today or a later date")
    return result.isoformat()


HOME_SECTIONS = {
    "resume", "pending", "deadlines", "chats", "saved", "suggest", "projects",
    "opportunities", "posts", "recent", "stats", "activity", "ledger", "people",
}


def layout_settings(data):
    layout = {}
    for key in ("order", "hidden", "pinned"):
        values = data.get(key, [])
        valid(
            isinstance(values, list)
            and len(values) <= len(HOME_SECTIONS)
            and all(isinstance(x, str) and x in HOME_SECTIONS for x in values)
            and len(values) == len(set(values)),
            "Invalid dashboard sections",
        )
        layout[key] = values
    valid(not set(layout["pinned"]).intersection(layout["hidden"]))
    return layout


def details(d, kind):
    meta = {
        k: text(d, k, 500, True)
        for k in (
            "condition",
            "location",
            "link",
            "eligibility",
            "organizer",
            "duration",
            "revisions",
            "original",
            "standard",
            "premium",
            "target",
            "pricing",
            "skills",
            "urgent",
            "terms",
        )
    }
    if kind=="Wanted":
        meta["private"]=d.get("identity")=="Hide my name"
        meta["rent_only"]=d.get("request_kind")=="Rental only"
    if d.get("poll"):
        choices = [s.strip() for s in text(d,"poll",600).splitlines() if s.strip()]
        valid(kind=="Post" and 2<=len(choices)<=6 and len(set(choices))==len(choices)
              and all(len(x)<=90 for x in choices),"Enter two to six different poll options")
        meta["poll"] = choices
    if d.get("event_date"):
        valid(kind=="Opportunity")
        meta["event_date"] = day(d["event_date"])
        valid(day(d["expires"])<=meta["event_date"],"Registration must close by the event date")
    if d.get("bundle"):
        valid(kind == "Sale", "Only sales support bundles")
        entries = text(d, "bundle", 1200).splitlines()
        valid(2 <= len(entries) <= 10, "Include two to ten items")
        bundle = []
        for entry in entries:
            label, sep, price = entry.rpartition("|")
            valid(sep and 0 < len(label.strip()) <= 80, "Use item name | price")
            bundle.append({"label": label.strip(), "price": amount(price.strip())})
        valid(amount(d.get("price")) < sum(x["price"] for x in bundle),
              "The bundle needs a discount")
        meta["bundle"] = bundle
    if meta["link"]:
        url = urlparse(meta["link"])
        valid(
            url.scheme == "https" and url.hostname and not url.username,
            "Use an HTTPS link",
        )
    if kind == "Group buy":
        group_orders.configure(meta,d,amount,valid,text)
    for k in ("original", "standard", "premium"):
        if meta[k]:
            amount(meta[k])
    if kind == "Rental":
        if d.get("hourly"):
            meta["hourly"] = amount(d["hourly"])
        valid(meta["condition"], "Record the starting condition")
    if kind == "Service" and (d.get("basic_scope") or meta["standard"] or meta["premium"] or d.get("custom")):
        meta["packages"] = packages.build(d, text, amount, valid)
        meta["pricing"] = "Package"
        for key in ("standard", "premium", "duration", "revisions"):
            meta.pop(key, None)
    return json.dumps(meta)


def expire_discounts(q, stamp):
    # Restore inventory prices only. Existing offers keep their quoted amount.
    for row in q("SELECT * FROM flash_deals WHERE ends<=?", (stamp,)).fetchall():
        q("UPDATE listings SET price=? WHERE id=?", (row["regular"], row["l"]))
        q("INSERT INTO prices VALUES(?,?,?)", (row["l"], row["regular"], row["ends"]))
        q("DELETE FROM flash_deals WHERE l=?", (row["l"],))


def install(app, db, user, now, signal, notify, blocked, throttle, origin):
    def listing(q, u, i, admin=False):
        a = q(
            "SELECT l.*,users.suspended FROM listings l JOIN users ON users.id=l.owner WHERE l.id=?",
            (i,),
        ).fetchone()
        allow(
            a
            and (
                admin
                or (
                    not a["hidden"]
                    and not a["suspended"]
                    and not blocked(q, u, a["owner"])
                )
            )
        )
        return a

    def order_details(q, u, order_id=None):
        scope = " AND d.id=?" if order_id is not None else ""
        params = (u, now(), u, u, u, u)
        if order_id is not None:
            params += (order_id,)
        deals = q(
            """SELECT d.*,l.title,l.owner,l.kind,t.unit,t.units,t.rate,t.begins,t.until_at,svc.terms service_terms,svc.demo_amount,
        CASE WHEN p.d IS NOT NULL THEN json_object(
            'proposed',p.proposed,'place',p.place,'meeting',p.meeting,
            'status',p.status,'version',p.version,
            'code',CASE WHEN d.u=? AND p.expires>? THEN p.code END
        ) END pickup_json,
        (SELECT count(*) FROM deal_chat m WHERE m.d=d.id AND m.u!=? AND m.id>coalesce(
            (SELECT last FROM channel_reads WHERE kind='order' AND channel=d.id AND u=?),0)) unread,
        (SELECT status FROM rental_cases c JOIN reports r ON r.id=c.report WHERE c.d=d.id) dispute
        FROM deals d JOIN listings l ON d.l=l.id LEFT JOIN rental_terms t ON t.d=d.id LEFT JOIN service_orders svc ON svc.d=d.id
        LEFT JOIN pickups p ON p.d=d.id AND d.stage IN ('Reserved','Booked')
        WHERE (d.u=? OR l.owner=?)""" + scope + " ORDER BY d.id DESC",
            params,
        ).fetchall()
        for order in deals:
            pickup = order.pop("pickup_json")
            if order["stage"] in ("Reserved","Booked"):
                order["pickup"] = json.loads(pickup) if pickup else None
        return deals

    def order_summaries(q, u):
        rows = q("""SELECT d.id,d.l,d.u,d.price,d.stage,l.title,l.owner,l.kind,p.place,
            (SELECT count(*) FROM deal_chat m WHERE m.d=d.id AND m.u!=? AND m.id>coalesce(
                (SELECT last FROM channel_reads WHERE kind='order' AND channel=d.id AND u=?),0)) unread
            FROM deals d JOIN listings l ON d.l=l.id
            LEFT JOIN pickups p ON p.d=d.id AND d.stage IN ('Reserved','Booked')
            WHERE d.u=? OR l.owner=? ORDER BY d.id DESC""", (u,u,u,u)).fetchall()
        for row in rows:
            place = row.pop("place")
            if place is not None:
                row["pickup"] = {"place": place}
        return rows

    def index(q, me, compact_orders=False):
        expire_discounts(q, now())
        rentals.expire(q)
        auctions.settle(q, now(), blocked, notify)
        u = me["id"]
        items = q(
            """SELECT l.*,(SELECT status FROM auctions WHERE l=l.id) auction,(SELECT ends FROM flash_deals WHERE l=l.id) flash_end,
        (SELECT regular FROM flash_deals WHERE l=l.id) regular,
        EXISTS(SELECT 1 FROM favorites WHERE l=l.id AND u=?) saved,
        (SELECT stamp FROM viewed WHERE l=l.id AND u=?) viewed,
        (SELECT group_concat(id) FROM pictures WHERE l=l.id) photos,
        (SELECT coalesce(sum(qty),0) FROM interests WHERE l=l.id AND kind='join') joined,
        (SELECT count(*) FROM interests WHERE l=l.id AND kind='like') likes,
        (SELECT group_concat(kind) FROM interests WHERE l=l.id AND u=?) mine,
        (SELECT round(avg(stars),1) FROM deals WHERE l=l.id) rating
        FROM listings l JOIN users a ON a.id=l.owner
        WHERE (l.hidden=0 OR ?=1) AND a.suspended=0 AND NOT EXISTS
        (SELECT 1 FROM blocks WHERE (u=? AND b=l.owner) OR (u=l.owner AND b=?)) ORDER BY l.id DESC""",
            (u, u, u, me["admin"], u, u),
        ).fetchall()
        for item in items:
            if item["kind"]=="Wanted" and item["owner"]!=u and not me["admin"] and json.loads(item["details"]).get("private"):
                item["owner"]=None
        deals = order_summaries(q, u) if compact_orders else order_details(q, u)
        settings = q(
            "SELECT settings FROM campus_preferences WHERE u=?", (u,)
        ).fetchone()
        return dict(
            store=bool(q("SELECT 1 FROM stores WHERE owner=?", (u,)).fetchone()),
            filters=q("SELECT id,name,criteria FROM product_filters WHERE u=? ORDER BY id DESC", (u,)).fetchall(),
            items=items,
            deals=deals,
            following=[
                a["target"] for a in q("SELECT target FROM following WHERE u=?", (u,))
            ],
            settings=json.loads(settings["settings"]) if settings else {},
        )

    @app.get("/campus/{i}")
    def detail(i: int, req: Request):
        with db() as q:
            me = user(q, req)
            u = me["id"]
            expire_discounts(q, now())
            rentals.expire(q)
            auctions.settle(q, now(), blocked, notify)
            a = listing(q, u, i, me["admin"])
            if json.loads(a["details"]).get("private") and a["owner"]!=u:
                a["owner"]=-1
            return dict(
                matches=matching.matches(q,a,u,blocked),
                group_order=group_orders.summary(q,a,u),
                votes=q("SELECT choice,count(*) n,max(u=?) mine FROM poll_votes WHERE l=? GROUP BY choice",(u,i)).fetchall(),
                registrations=q("SELECT u,attended FROM registrations WHERE l=? AND (? OR u=?)",
                                (i,a["owner"]==u,u)).fetchall(),
                response_hours=q("""SELECT CASE WHEN count(*)>=3 THEN round(avg(delay)/3600,1) END hours
                    FROM (SELECT min(c.stamp)-d.stamp delay FROM listings l JOIN deals d ON d.l=l.id
                          JOIN deal_chat c ON c.d=d.id AND c.u=l.owner
                          WHERE l.owner=? AND NOT l.hidden AND l.kind IN ('Sale','Rental','Service')
                          GROUP BY d.id ORDER BY d.id DESC LIMIT 30)""", (a["owner"],)).fetchone()["hours"],
                store=bool(q("SELECT 1 FROM stores WHERE owner=?", (a["owner"],)).fetchone()),
                zone=rentals.datetime.now().astimezone().tzname(), server_day=date.today().isoformat(),
                calendar=rentals.calendar(q, i) if a["kind"] == "Rental" else [],
                auction=auctions.info(q, i, u),
                comments=q(
                    "SELECT * FROM responses WHERE l=? ORDER BY id DESC LIMIT 100", (i,)
                ).fetchall(),
                watch=q("SELECT target FROM price_targets WHERE l=? AND u=?", (i,u)).fetchone(),
                prices=q(
                    "SELECT price,stamp FROM prices WHERE l=? ORDER BY rowid DESC LIMIT 50",
                    (i,),
                ).fetchall(),
                members=(
                    q(
                        "SELECT u,qty FROM interests WHERE l=? AND kind='join'", (i,)
                    ).fetchall()
                    if a["owner"] == u
                    else []
                ),
                reviews=q(
                    "SELECT stars,feedback FROM deals WHERE l=? AND stars IS NOT NULL",
                    (i,),
                ).fetchall(),
            )

    @app.get("/pickups")
    def pickup_schedule(req: Request):
        with db() as q:
            return pickups.schedule(q, user(q, req)["id"])

    @app.get("/pickups/{i}.ics")
    def pickup_event(i: int, version: int, req: Request, reminder: int = 0):
        with db() as q:
            meetings = pickups.schedule(q, user(q, req)["id"], i)
            allow(meetings)
            meeting = meetings[0]
            valid(meeting["status"] == "Agreed" and meeting["version"] == version,
                  "Meeting changed. Refresh the pickup schedule.", 409)
            valid(reminder in (0, 15, 30, 60), "Choose a listed reminder time")
            return Response(pickups.calendar_event(meeting, reminder), media_type="text/calendar",
                            headers={"Content-Disposition": f"attachment; filename=pickup-{i}.ics"})

    @app.get("/thread/{i}")
    def thread(i: int, req: Request, before: int = 0, detail: bool = False):
        with db() as q:
            u = user(q, req)["id"]
            if detail:
                orders = order_details(q, u, i)
                allow(orders)
                return dict(order=orders[0], messages=channels.page(q, "order", i, before))
            allow(
                q(
                    "SELECT 1 FROM deals d JOIN listings l ON d.l=l.id WHERE d.id=? AND (u=? OR owner=?)",
                    (i, u, u),
                ).fetchone()
            )
            return channels.page(q,"order",i,before)

    @app.get("/picture/{i}")
    def picture(i: int, req: Request):
        with db() as q:
            me = user(q, req)
            x = q("SELECT l FROM pictures WHERE id=?", (i,)).fetchone()
            allow(x)
            listing(q, me["id"], x["l"], me["admin"])
            return Response(
                q("SELECT content FROM pictures WHERE id=?", (i,)).fetchone()[
                    "content"
                ],
                media_type="image/jpeg",
            )

    @app.get("/share/{i}")
    def qr(i: int, req: Request):
        with db() as q:
            listing(q, user(q, req)["id"], i)
        buf = io.BytesIO()
        qrcode.make(origin + "/#listing-" + str(i)).save(buf, format="PNG")
        return Response(buf.getvalue(), media_type="image/png")

    def normalize(file):
        try:
            with Image.open(file.file, formats=["JPEG", "PNG", "WEBP"]) as im:
                if im.width * im.height > 12000000:
                    raise ValueError()
                im.thumbnail((1280, 1280))
                buf = io.BytesIO()
                layer = ImageOps.exif_transpose(im).convert("RGBA")
                canvas = Image.new("RGB", layer.size, "#eef4ff")
                canvas.paste(layer, mask=layer.getchannel("A"))
                canvas.save(buf, format="JPEG", quality=84)
        except (ValueError, OSError, Image.DecompressionBombError, SyntaxError):
            raise HTTPException(422, "Upload a JPEG, PNG or WebP under 12 megapixels")
        return buf

    @app.post("/file/copilot/draft/photo")
    def draft_photo(req: Request, file: UploadFile):
        from assistant_api import suggest
        with db() as q:
            u = user(q,req)["id"]
            allow(req.headers.get("X-Photo-Consent") == "yes")
            throttle("ai"+str(u),5)
        image = normalize(file).getvalue()
        return suggest("Draft a short title, suggested category and description. List questions for the seller.",image)

    def store_access(q, u, i):
        allow(not blocked(q, u, i) and q(
            "SELECT 1 FROM stores s JOIN users a ON s.owner=a.id WHERE owner=? AND NOT a.suspended",
            (i,)).fetchone())

    @app.get("/stores/{i}")
    def store(i: int, req: Request):
        with db() as q:
            u = user(q, req)["id"]
            store_access(q, u, i)
            record = q("SELECT * FROM stores WHERE owner=?", (i,)).fetchone()
            if i != u:
                q("UPDATE stores SET visits=visits+1 WHERE owner=?", (i,))
                del record["visits"]
            else:
                record["completed"] = q("""SELECT count(*) n FROM deals d JOIN listings l ON d.l=l.id
                    WHERE l.owner=? AND l.kind IN ('Sale','Rental','Service') AND d.stage='Completed'""",
                    (i,)).fetchone()["n"]
            record["images"] = [r["slot"] for r in q("SELECT slot FROM store_images WHERE owner=?", (i,))]
            record["reviews"] = q("""SELECT d.stars,d.feedback,l.title FROM deals d JOIN listings l ON d.l=l.id
                WHERE l.owner=? AND NOT l.hidden AND l.kind IN ('Sale','Rental','Service')
                AND d.stage='Completed' AND d.stars IS NOT NULL ORDER BY d.id DESC LIMIT 20""", (i,)).fetchall()
            return record

    @app.get("/stores/{i}/{slot}")
    def branding(i: int, slot: str, req: Request):
        with db() as q:
            store_access(q, user(q, req)["id"], i)
            if slot != "qr":
                image = q("SELECT content FROM store_images WHERE owner=? AND slot=?", (i,slot)).fetchone()
                allow(image)
                return Response(image["content"], media_type="image/jpeg")
        buf = io.BytesIO()
        qrcode.make(origin + "/#store-" + str(i)).save(buf, format="PNG")
        return Response(buf.getvalue(), media_type="image/png")

    @app.post("/file/store/image/{slot}")
    def brand(slot: str, req: Request, file: UploadFile):
        valid(slot in ("cover", "logo"))
        with db() as q:
            u = user(q, req)["id"]
            store_access(q, u, u)
            throttle("picture" + str(u), 20)
        buf = normalize(file)
        with db() as q:
            allow(user(q, req)["id"] == u)
            store_access(q, u, u)
            q("INSERT OR REPLACE INTO store_images VALUES(?,?,?)", (u,slot,buf.getvalue()))
        return {}

    def evidence_access(q, req, j, write=False):
        me = user(q, req)
        o = q("""SELECT d.u,l.owner,d.stage FROM deals d JOIN listings l ON l.id=d.l
                 WHERE d.id=? AND l.kind='Rental'""", (j,)).fetchone()
        allow(o)
        if me["id"] not in (o["u"], o["owner"]):
            allow(not write and me["admin"] and q("""SELECT 1 FROM rental_cases c
                  JOIN reports r ON r.id=c.report WHERE c.d=? AND r.status='Open'""", (j,)).fetchone())
        else:
            allow(not blocked(q, o["owner"], o["u"]))
        if write:
            allow(o["stage"] in ("Borrowed", "Returning"))
            valid(q("SELECT count(*) n FROM return_proof WHERE d=? AND u=?",
                    (j,me["id"])).fetchone()["n"] < 3, "Three photos per participant")
        return me["id"]

    @app.post("/file/rental/proof/{j}")
    def upload_proof(j: int, req: Request, file: UploadFile):
        with db() as q:
            u = evidence_access(q, req, j, True)
            throttle("picture" + str(u), 20)
        buf = normalize(file)
        with db() as q:
            allow(u == evidence_access(q, req, j, True))
            q("INSERT INTO return_proof(d,u,stamp,content) VALUES(?,?,?,?)",
              (j,u,now(),buf.getvalue()))
        return {}

    @app.get("/proof/{j}")
    def evidence(j: int, req: Request):
        with db() as q:
            evidence_access(q, req, j)
            return q("SELECT id,u,stamp FROM return_proof WHERE d=? ORDER BY id", (j,)).fetchall()

    @app.get("/proof/{j}/{photo}")
    def evidence_file(j: int, photo: int, req: Request):
        with db() as q:
            evidence_access(q, req, j)
            row = q("SELECT content FROM return_proof WHERE d=? AND id=?", (j,photo)).fetchone()
            allow(row)
            return Response(row["content"], media_type="image/jpeg")

    @app.post("/file/listing/photo/{i}")
    def photo(i: int, req: Request, file: UploadFile):
        with db() as q:
            u = user(q, req)["id"]
            allow(listing(q, u, i)["owner"] == u)
            throttle("picture" + str(u), 20)
        buf = normalize(file)
        with db() as q:
            allow(user(q, req)["id"] == u and listing(q, u, i)["owner"] == u)
            valid(
                q("SELECT count(*) n FROM pictures WHERE l=?", (i,)).fetchone()["n"]
                < 5,
                "Five photos maximum",
            )
            q("INSERT INTO pictures(l,content) VALUES(?,?)", (i, buf.getvalue()))
        return {}

    @app.post("/campus/{action}")
    async def change(action: str, d: dict, req: Request):
        with db() as q:
            me = user(q, req)
            u = me["id"]
            ids = {u}
            result = {}
            expire_discounts(q, now())
            rentals.expire(q)
            auctions.settle(q, now(), blocked, notify)
            throttle("campus" + str(u), 100)

            def alert(who, body):
                ids.add(who)
                notify(q, [who], None, body)

            if action == "store":
                q("""INSERT INTO stores(owner,name,description,availability,policies) VALUES(?,?,?,?,?)
                     ON CONFLICT(owner) DO UPDATE SET name=excluded.name,description=excluded.description,
                     availability=excluded.availability,policies=excluded.policies""",
                  (u, text(d,"name",60), text(d,"description",600), text(d,"availability",120),
                   text(d,"policies",600)))
                return {}
            if action == "unpublish":
                q("DELETE FROM stores WHERE owner=?", (u,))
                return {}

            if action == "search":
                return discovery.search(q, u, d)

            if action == "filter_save":
                label = text(d, "name", 48)
                criteria = discovery.validate(d.get("filters")).model_dump(exclude_defaults=True)
                valid(criteria, "Select at least one filter")
                valid(not q("SELECT id FROM product_filters WHERE u=? AND name=?", (u, label)).fetchone(),
                      "Choose a different name")
                valid(q("SELECT count(*) n FROM product_filters WHERE u=?", (u,)).fetchone()["n"] < 20,
                      "Remove one of your saved filters first")
                q("INSERT INTO product_filters(u,name,criteria) VALUES(?,?,?)",
                  (u, label, json.dumps(criteria)))
                return {}
            if action == "filter_remove":
                allow(q("DELETE FROM product_filters WHERE id=? AND u=?", (amount(d.get("id")), u)).rowcount)
                return {}

            if action == "post":
                kind = text(d, "kind")
                valid(kind in KINDS)
                price = amount(
                    d.get("price") or 0,
                    (
                        1
                        if kind in ("Sale", "Wanted", "Service", "Rental", "Group buy")
                        else 0
                    ),
                )
                name = text(d, "title", 100)
                valid(
                    not q(
                        "SELECT 1 FROM listings WHERE owner=? AND title=? AND kind=? AND state='Open' AND expires>=?",
                        (u, name, kind, date.today().isoformat()),
                    ).fetchone(),
                    "This title is already listed",
                )
                i = q(
                    "INSERT INTO listings(owner,kind,title,description,category,price,details,expires,created) VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        u,
                        kind,
                        name,
                        text(d, "description", 2500),
                        text(d, "category", 80),
                        price,
                        details(d, kind),
                        day(d.get("expires")),
                        now(),
                    ),
                ).lastrowid
                q("INSERT INTO prices VALUES(?,?,?)", (i, price, now()))
                if d.get("club"):
                    club=amount(d["club"])
                    allow(kind in ("Post","Opportunity") and q(
                        "SELECT 1 FROM clubs WHERE id=? AND owner=? AND approved IS NOT NULL",(club,u)).fetchone())
                    q("INSERT INTO club_posts VALUES(?,?)",(i,club))
                    for member in q("SELECT u FROM club_members WHERE club=? AND accepted",(club,)).fetchall():
                        if not blocked(q,u,member["u"]):
                            alert(member["u"],"Club news · "+name)
                if any(d.get(key) for key in ("auction_minutes", "increment", "reserve")):
                    auctions.create(q, i, d, price, now(), amount, valid)
                result["id"] = i
                activity.enqueue(q,i,now(),blocked)
                ids.update(activity.flush(q,now(),blocked))
                followers=[] if kind=="Wanted" and d.get("identity")=="Hide my name" else q(
                    "SELECT u FROM following WHERE target=?", (u,)).fetchall()
                for f in followers:
                    if not blocked(q, u, f["u"]):
                        alert(f["u"], me["name"] + " posted " + name)
            elif action=="alerts":
                frequency=text(d,"frequency")
                valid(frequency in ("Instant","Daily","Weekly","Off"))
                start,end=None,None
                if d.get("start") not in (None,"") or d.get("finish") not in (None,""):
                    start,end=amount(d.get("start"),0),amount(d.get("finish"),0)
                    valid(max(start,end)<24 and start!=end,"Use different hours from 0 to 23")
                q("INSERT OR REPLACE INTO alert_settings VALUES(?,?,?,?)",(u,frequency,start,end))
                if frequency=="Off":
                    q("DELETE FROM search_hits WHERE u=? AND event IS NULL",(u,))
                else:
                    due=activity.delivery(dict(frequency=frequency,start=start,finish=end),now())
                    q("UPDATE search_hits SET due=? WHERE u=? AND event IS NULL",(due,u))
            elif action in ("settings", "layout"):
                row = q("SELECT settings FROM campus_preferences WHERE u=?", (u,)).fetchone()
                settings = json.loads(row["settings"]) if row else {}
                if action == "layout":
                    settings["layout"] = layout_settings(d)
                else:
                    settings["sections"] = [
                        k for k in ("recent", "suggest", "activity", "stats") if d.get(k)
                    ]
                    if "searches" in d:
                        settings["searches"] = d["searches"]
                settings.setdefault("searches", [])
                valid(
                    isinstance(settings["searches"], list)
                    and len(settings["searches"]) <= 20
                    and all(
                        isinstance(s, str) and len(s) <= 90
                        for s in settings["searches"]
                    )
                )
                q(
                    "INSERT OR REPLACE INTO campus_preferences VALUES(?,?)",
                    (u, json.dumps(settings)),
                )
            elif action == "follow":
                target = amount(d.get("id"))
                allow(
                    u != target
                    and not blocked(q, u, target)
                    and q(
                        "SELECT 1 FROM users WHERE id=? AND suspended=0", (target,)
                    ).fetchone()
                )
                if not q(
                    "DELETE FROM following WHERE u=? AND target=?", (u, target)
                ).rowcount:
                    q("INSERT INTO following VALUES(?,?)", (u, target))
            else:
                i = amount(d.get("id"))
                a = listing(q, u, i, me["admin"] and action in ("hide", "verify"))
                owner = a["owner"]
                mine = owner == u
                kind = a["kind"]
                meta = json.loads(a["details"])
                active = (
                    a["state"] == "Open" and a["expires"] >= date.today().isoformat()
                )
                subject = a["title"]
                if meta.get("private"):
                    allow(action not in ("offer","comment"))
                if kind=="Group buy":
                    allow(action not in ("price","relist"))
                    if action=="join":
                        allow(not mine)
                        existing=q("SELECT 1 FROM interests WHERE l=? AND u=? AND kind='join'",(i,u)).fetchone()
                        if d.get("intent"):
                            valid(d["intent"]==("withdraw" if existing else "confirm"),"Refresh your order",409)
                        if existing:
                            q("DELETE FROM group_choices WHERE l=? AND u=?",(i,u))
                auction = auctions.info(q, i, u)
                if auction:
                    allow(action not in ("offer", "price", "flash", "relist", "watch"))
                    if action == "close":
                        allow(mine and active and not auction["history"])
                        q("UPDATE auctions SET status='Cancelled' WHERE l=?", (i,))
                if action in ("blackout", "unblock_date"):
                    allow(kind == "Rental" and mine)
                    if action == "blackout":
                        first, last, _, _ = rentals.window(d, a["expires"], day, valid)
                        rentals.available(q, i, first, last, valid)
                        q("INSERT INTO rental_blocks(l,begins,until_at) VALUES(?,?,?)", (i,first,last))
                    else:
                        q("DELETE FROM rental_blocks WHERE l=? AND id=?", (i,amount(d.get("block"))))
                elif action == "bid":
                    allow(auction and active and not mine)
                    auctions.bid(q, auction, d, u, now(), amount, valid)
                    ids.add(owner)
                elif action == "view":
                    q("INSERT OR REPLACE INTO viewed VALUES(?,?,?)", (u, i, now()))
                    return {}
                elif action == "vote":
                    allow(active and kind=="Post" and meta.get("poll"))
                    choice = amount(d.get("choice"),0)
                    valid(choice<len(meta["poll"]))
                    q("INSERT OR REPLACE INTO poll_votes VALUES(?,?,?)",(i,u,choice))
                elif action in ("register_event","leave_event","attend"):
                    allow(kind=="Opportunity" and meta.get("event_date"))
                    if action=="attend":
                        allow(mine)
                        valid(meta["event_date"] <= date.today().isoformat(),"Event has not started")
                        target = amount(d.get("member"))
                        allow(not blocked(q,u,target) and q("""UPDATE registrations SET attended=1
                              WHERE l=? AND u=? AND attended=0""",(i,target)).rowcount)
                        alert(target,"Attendance confirmed · "+subject)
                    elif action=="register_event":
                        allow(not mine and active and meta["event_date"]>=date.today().isoformat())
                        valid(q("INSERT OR IGNORE INTO registrations(l,u) VALUES(?,?)",(i,u)).rowcount,
                              "Already registered",409)
                        alert(owner,"New event registration · "+subject)
                    else:
                        allow(q("DELETE FROM registrations WHERE l=? AND u=? AND attended=0",(i,u)).rowcount)
                elif action == "watch":
                    allow(not mine and active and kind in ("Sale", "Rental", "Service"))
                    target = amount(d.get("target"), 0)
                    valid(target < a["price"], "Choose a target below the current price")
                    q("DELETE FROM price_targets WHERE l=? AND u=?", (i,u))
                    if target:
                        q("INSERT INTO price_targets VALUES(?,?,?)", (i,u,target))
                elif action == "save":
                    if not q(
                        "DELETE FROM favorites WHERE l=? AND u=?", (i, u)
                    ).rowcount:
                        q("INSERT INTO favorites VALUES(?,?)", (i, u))
                elif action=="finalize_group":
                    allow(mine and kind=="Group buy" and a["state"]=="Open")
                    group_orders.finalize(q,a,u,d,valid,amount,alert)
                elif action in ("join", "like", "applied"):
                    valid(active, "Listing unavailable")
                    if not q(
                        "DELETE FROM interests WHERE l=? AND u=? AND kind=?",
                        (i, u, action),
                    ).rowcount:
                        qty = (
                            amount(d.get("qty", 1))
                            if action == "join" and kind == "Group buy"
                            else 1
                        )
                        if kind == "Group buy" and action == "join":
                            q("INSERT INTO group_choices VALUES(?,?,?,?,?)",
                              (i,u,text(d,"size",30,True),text(d,"colour",30,True),text(d,"custom",60,True)))
                            taken = q(
                                "SELECT coalesce(sum(qty),0) n FROM interests WHERE l=? AND kind='join'",
                                (i,),
                            ).fetchone()["n"]
                            valid(
                                qty + taken <= int(meta["target"]),
                                "Quantity exceeds remaining target",
                            )
                        q("INSERT INTO interests VALUES(?,?,?,?)", (i, u, action, qty))
                        if action == "join":
                            alert(owner, "New participant · " + subject)
                elif action == "comment":
                    valid(active, "Listing unavailable")
                    q(
                        "INSERT INTO responses(l,u,body,stamp) VALUES(?,?,?,?)",
                        (i, u, text(d, "body", 1500), now()),
                    )
                    alert(owner, "New comment · " + subject)
                elif action == "report":
                    allow(not mine)
                    q(
                        "INSERT INTO reports(u,target,body,status) VALUES(?,?,?,'Open')",
                        (u, owner, f"Listing #{i} · " + text(d, "body", 1500)),
                    )
                elif action in ("hide", "verify"):
                    allow(me["admin"])
                    if action == "hide":
                        q("DELETE FROM previews WHERE listing=?", (i,))
                        q("DELETE FROM price_targets WHERE l=?", (i,))
                        valid(
                            a["state"] == "Open" or a["hidden"],
                            "Cannot hide an active handoff",
                        )
                        q("UPDATE listings SET hidden=1-hidden WHERE id=?", (i,))
                    else:
                        valid(kind == "Opportunity")
                        q("UPDATE listings SET checked=1-checked WHERE id=?", (i,))
                    alert(owner, "Moderation update · " + subject)
                elif action in ("price", "flash"):
                    allow(mine and active and a["price"])
                    price = amount(d.get("price"))
                    valid(not q("SELECT 1 FROM flash_deals WHERE l=?", (i,)).fetchone(),
                          "A timed discount is already running")
                    if action == "flash":
                        minutes = amount(d.get("minutes"))
                        valid(kind == "Sale" and price < a["price"] and minutes <= 10080,
                              "Choose a lower sale price and a duration of up to seven days")
                        q("INSERT INTO flash_deals VALUES(?,?,?)", (i,a["price"],now()+60*minutes))
                    if meta.get("bundle"):
                        valid(price < sum(x["price"] for x in meta["bundle"]),
                              "The bundle needs a discount")
                    q("UPDATE listings SET price=? WHERE id=?", (price, i))
                    q("INSERT INTO prices VALUES(?,?,?)", (i, price, now()))
                    if price < a["price"]:
                        for f in q(
                            """SELECT u, target FROM price_targets WHERE l=? AND target>=?
                            UNION ALL SELECT u, NULL FROM favorites f WHERE l=?
                            AND NOT EXISTS (SELECT 1 FROM price_targets t WHERE t.l=f.l AND t.u=f.u)""",
                            (i, price, i),
                        ).fetchall():
                            if not blocked(q, u, f["u"]):
                                label = "Target reached" if f["target"] else "Price dropped"
                                alert(f["u"], f"{label} to INR {price} · " + subject)
                        q("DELETE FROM price_targets WHERE l=? AND target>=?", (i, price))
                elif action in ("close", "relist"):
                    allow(
                        mine and a["state"] not in ("Reserved", "Borrowed", "Returning")
                    )
                    q("DELETE FROM previews WHERE listing=?", (i,))
                    q("DELETE FROM price_targets WHERE l=?", (i,))
                    if action == "close":
                        valid(not q("SELECT 1 FROM deals WHERE l=? AND stage='Booked'", (i,)).fetchone(),
                              "Cancel scheduled bookings first", 409)
                        q("UPDATE listings SET state='Closed' WHERE id=?", (i,))
                        q(
                            "UPDATE deals SET stage='Declined' WHERE l=? AND stage='Offered'",
                            (i,),
                        )
                    else:
                        q(
                            "UPDATE listings SET state='Open',expires=? WHERE id=?",
                            (day(d.get("expires")), i),
                        )
                elif action == "offer":
                    allow(not mine and active and kind in TRADE)
                    price = amount(d.get("price") or 0, 1 if a["price"] else 0)
                    if d.get("quote") is not None:
                        valid(amount(d["quote"], 0) == a["price"], "Price changed. Reopen this listing.", 409)
                    start = end = ""
                    if kind == "Rental":
                        first, last, units, unit = rentals.window(d, a["expires"], day, valid)
                        rentals.available(q, i, first, last, valid)
                        start, end = day(d["starts"]), day(d["ends"])
                        rate = meta.get("hourly") if unit == "Hour" else price
                        valid(rate, "Hourly rentals unavailable")
                        if unit == "Day" and meta["pricing"] == "Fixed":
                            valid(rate == a["price"], "Price is fixed")
                        price = amount(rate * units)
                    elif kind == "Service" and meta.get("packages"):
                        terms, price = packages.select(d, meta["packages"], a["price"], text, amount, valid)
                    elif meta["pricing"] == "Fixed":
                        valid(price == a["price"], "Price is fixed")
                    valid(
                        not q(
                            "SELECT 1 FROM deals WHERE l=? AND u=? AND stage='Offered'",
                            (i, u),
                        ).fetchone(),
                        "An offer is already pending",
                    )
                    result["deal"] = q(
                        "INSERT INTO deals(l,u,price,note,starts,ends,stamp) VALUES(?,?,?,?,?,?,?)",
                        (i, u, price, text(d, "note", 1500), start, end, now()),
                    ).lastrowid
                    if kind == "Rental":
                        q("INSERT INTO rental_terms VALUES(?,?,?,?,?,?)",
                          (result["deal"], first, last, units, rate, unit))
                    if kind == "Service" and meta.get("packages"):
                        q("INSERT INTO service_orders(d,terms) VALUES(?,?)",
                          (result["deal"], json.dumps(terms)))
                    alert(owner, "New offer · " + subject)
                else:
                    j = amount(d.get("deal"))
                    o = q("SELECT * FROM deals WHERE id=? AND l=?", (j, i)).fetchone()
                    allow(o and u in (owner, o["u"]) and not blocked(q, owner, o["u"]))
                    other = o["u"] if mine else owner
                    stage = o["stage"]
                    new = stage
                    if action in ("meet","agree","issue_code","failed_pickup"):
                        allow(stage in ("Booked","Reserved") and kind!="Service")
                        allow((action=="issue_code" or not o["buyer_ok"]) and not o["seller_ok"])
                        if action=="issue_code":
                            allow(not mine)
                        pickups.update(q,u,j,d,action,now,text,allow,valid,amount,other)
                    elif action == "demo_service":
                        allow(not mine and kind == "Service" and stage == "Reserved")
                        valid(q("""UPDATE service_orders SET demo_amount=?,demo_stamp=?
                                   WHERE d=? AND demo_amount IS NULL""", (o["price"],now(),j)).rowcount,
                              "Demo checkout unavailable", 409)
                    elif action == "damage":
                        allow(kind == "Rental" and stage in ("Borrowed", "Returning"))
                        valid(not q("SELECT 1 FROM rental_cases WHERE d=?", (j,)).fetchone(),
                              "This order already has a case", 409)
                        report = q("INSERT INTO reports(u,target,body,status) VALUES(?,?,?,'Open')",
                                   (u,other,f"Rental #{j} · " + text(d,"body",1000))).lastrowid
                        q("INSERT INTO rental_cases VALUES(?,?)", (j,report))
                    elif action == "thread_read":
                        channels.read(q,"order",j,u,d.get("last"))
                        return {}
                    elif action == "talk":
                        result["message"], fresh = channels.send(
                            q,"order",j,u,text(d,"body",1500),d.get("nonce"),now())
                        if not fresh:
                            return result
                    elif action == "accept":
                        allow(mine and stage == "Offered" and (
                            a["state"] == "Awaiting seller" if auction else active))
                        if auction:
                            allow(not q("SELECT suspended FROM users WHERE id=?", (o["u"],)).fetchone()["suspended"])
                            q("UPDATE auctions SET status='Confirmed' WHERE l=?", (i,))
                        if kind == "Rental":
                            day(o["starts"])
                            term = q("SELECT * FROM rental_terms WHERE d=?", (j,)).fetchone()
                            if not term:
                                first, last, units, unit = rentals.window(o, a["expires"], day, valid)
                                q("INSERT INTO rental_terms VALUES(?,?,?,?,?,?)",
                                  (j,first,last,units,o["price"],unit))
                                q("UPDATE deals SET price=? WHERE id=?", (amount(o["price"]*units),j))
                            else:
                                first, last = term["begins"], term["until_at"]
                                if term["unit"] == "Hour":
                                    valid(first >= rentals.datetime.now().isoformat(), "Pickup has passed")
                            rentals.available(q, i, first, last, valid)
                            new = "Booked"
                        else:
                            new = "Reserved"
                            q("DELETE FROM previews WHERE listing=?", (i,))
                            q("DELETE FROM price_targets WHERE l=?", (i,))
                            q(
                                "UPDATE deals SET stage='Declined' WHERE l=? AND id!=? AND stage='Offered'",
                                (i, j),
                            )
                            q("UPDATE listings SET state='Reserved' WHERE id=?", (i,))
                    elif action == "cancel":
                        allow(
                            stage in ("Offered", "Reserved", "Booked")
                            and not o["seller_ok"]
                            and not o["buyer_ok"]
                        )
                        new = "Cancelled"
                        if auction:
                            q("UPDATE auctions SET status='Cancelled' WHERE l=?", (i,))
                            q("UPDATE listings SET state='Closed' WHERE id=?", (i,))
                        elif stage == "Reserved":
                            q("UPDATE listings SET state='Open' WHERE id=?", (i,))
                    elif action == "confirm":
                        allow(stage in ("Booked", "Reserved", "Returning"))
                        if stage == "Returning":
                            valid(not q("""SELECT 1 FROM rental_cases c JOIN reports r ON r.id=c.report
                                      WHERE c.d=? AND r.status='Open'""",(j,)).fetchone(),
                                  "Wait for dispute resolution", 409)
                        if stage == "Booked":
                            allow(not q("SELECT 1 FROM deals WHERE l=? AND stage IN ('Borrowed','Returning','Reserved')", (i,)).fetchone())
                            term = q("SELECT * FROM rental_terms WHERE d=?", (j,)).fetchone()
                            valid(term["begins"] <= rentals.datetime.now().isoformat() < term["until_at"],
                                  "Confirm during the booking window")
                        if stage!="Returning":
                            pickups.verify(q,j,d,mine,now,allow,valid)
                        key = "seller_ok" if mine else "buyer_ok"
                        allow(not o[key])
                        q(f"UPDATE deals SET {key}=1 WHERE id=?", (j,))
                        if o["buyer_ok" if mine else "seller_ok"]:
                            new = (
                                "Borrowed"
                                if kind == "Rental" and stage in ("Booked","Reserved")
                                else "Completed"
                            )
                            state = (
                                "Borrowed"
                                if new == "Borrowed"
                                else (
                                    "Open"
                                    if kind in ("Service", "Rental")
                                    else "Sold" if kind == "Sale" else "Closed"
                                )
                            )
                            q("UPDATE listings SET state=? WHERE id=?", (state, i))
                            q(
                                "UPDATE deals SET buyer_ok=0,seller_ok=0,finished=? WHERE id=?",
                                (now() if new == "Completed" else None, j),
                            )
                    elif action == "return":
                        allow(not mine and stage == "Borrowed")
                        q(
                            "INSERT INTO deal_chat(d,u,body,stamp) VALUES(?,?,?,?)",
                            (j, u, "Return condition · " + text(d, "body", 500), now()),
                        )
                        new = "Returning"
                        q("UPDATE listings SET state='Returning' WHERE id=?", (i,))
                    elif action == "review":
                        allow(stage == "Completed" and not mine and not o["stars"])
                        n = amount(d.get("stars"))
                        valid(n <= 5)
                        q(
                            "UPDATE deals SET stars=?,feedback=? WHERE id=?",
                            (n, text(d, "body", 500), j),
                        )
                    else:
                        valid(False)
                    q("UPDATE deals SET stage=? WHERE id=?", (new, j))
                    event = {"meet":"Meeting proposed","agree":"Meeting agreed",
                             "issue_code":"Handover code ready","failed_pickup":"Pickup reported","talk": "New message", "review": "Review posted",
                             "demo_service": "Demo checkout recorded", "damage": "Rental dispute opened"}.get(
                                 action, "Handoff confirmation" if new == stage else new)
                    alert(other, subject + " · " + event)
            if action not in ("view", "save", "like"):
                q(
                    "INSERT INTO audit(u,action,ref,created) VALUES(?,?,?,?)",
                    (
                        u,
                        "campus/" + action,
                        d.get("id") if type(d.get("id")) == int else None,
                        now(),
                    ),
                )
        await signal(ids)
        return result

    return index
