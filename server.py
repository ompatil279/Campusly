import os, sqlite3, time, secrets, hashlib, json, re, asyncio, io, smtplib, ssl
from collections import defaultdict, deque
from contextlib import asynccontextmanager, suppress
from database import db, migrate
import activity, auctions, rentals, logging, studio, channels, passport, teams
import polls, whiteboard
from datetime import date
from email.message import EmailMessage
from pathlib import Path
from fastapi import (
    WebSocketDisconnect,
    FastAPI,
    Request,
    WebSocket,
    HTTPException,
    UploadFile,
)
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from reportlab.pdfgen.canvas import Canvas
from textwrap import wrap


def expire_offers(q):
    ids = set()
    due = q("""SELECT v.id,v.r,r.c,p.owner FROM offer_limits e JOIN versions v ON v.id=e.v
               JOIN rooms r ON r.id=v.r JOIN projects p ON p.id=r.p
               WHERE e.deadline<=? AND v.status='Pending'""", (now(),)).fetchall()
    for offer in due:
        q("UPDATE versions SET status='Expired' WHERE id=?", (offer["id"],))
        q("""UPDATE rooms SET status=CASE WHEN EXISTS(SELECT 1 FROM spaces WHERE r=?)
             THEN 'Agreed' ELSE 'Expired' END WHERE id=?""", (offer["r"], offer["r"]))
        ids.update(parties(offer))
        notify(q, parties(offer), offer["r"], f"Offer #{offer['id']} expired")
    return ids


def settle_due():
    with db() as q:
        return auctions.settle(q, now(), blocked, notify) | rentals.remind(q, notify) | expire_offers(q) | activity.flush(q,now(),blocked)


async def market_timer():
    while True:
        try:
            ids = await asyncio.to_thread(settle_due)
            if ids:
                await signal(ids)
        except sqlite3.Error:
            logging.exception("Marketplace sweep will retry")
        await asyncio.sleep(15)


@asynccontextmanager
async def lifespan(app):
    timer = asyncio.create_task(market_timer())
    try:
        yield
    finally:
        timer.cancel()
        with suppress(asyncio.CancelledError):
            await timer


app = FastAPI(title="Campusly", version="0.1", lifespan=lifespan)
origin = os.getenv("ORIGIN", "http://localhost:8000").rstrip("/")
secure = origin.startswith("https:")
now = lambda: int(time.time())
digest = lambda s: hashlib.sha256(s.encode()).hexdigest()
limits = defaultdict(deque)
clients = {}


def check(ok, msg="Access denied", code=403):
    if not ok:
        raise HTTPException(code, msg)


def require(ok, msg="Check the entered values"):
    check(ok, msg, 422)


def field(d, k, n=4000):
    s = d.get(k)
    require(isinstance(s, str) and 0 < len(s.strip()) <= n, "Check " + k)
    return s.strip()


def number(v, maximum=100000000):
    require(
        str(v).isascii()
        and str(v).isdigit()
        and len(str(v)) <= 10
        and 0 < int(v) <= maximum,
        "Enter a positive whole number within limits",
    )
    return int(v)


migrate()


def user(q, req):
    u = q(
        "SELECT id,email,name,profile,admin,verified FROM users JOIN sessions ON u=id WHERE token=? AND expires>? AND suspended=0",
        (digest(req.cookies.get("pact", "")), now()),
    ).fetchone()
    check(u, "Please sign in", 401)
    return u


def throttle(key, count):
    a = limits[key]
    while a and a[0] < now() - 60:
        a.popleft()
    check(len(a) < count, "Try again in a minute", 429)
    a.append(now())


@app.middleware("http")
async def headers(req, call):
    if req.method == "POST":
        if req.url.path != "/stripe/webhook" and (
            req.headers.get("origin", origin) != origin
            or req.headers.get("X-Pact") != "1"
        ):
            return Response(status_code=403)
        if not req.headers.get("content-length", "").isdigit() or int(
            req.headers["content-length"]
        ) > (5300000 if req.url.path.startswith("/file/") else 48000):
            return Response(status_code=413)
    res = await call(req)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )
    return res


def password(s, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + hashlib.scrypt(
            s.encode(), salt=salt.encode(), n=32768, r=8, p=1, maxmem=67108864
        ).hex()
    )


@app.post("/auth/{action}")
def auth(action: str, d: dict, req: Request, res: Response):
    throttle(req.client.host + "auth", 25)
    with db() as q:
        if action == "logout":
            q(
                "DELETE FROM sessions WHERE token=?",
                (digest(req.cookies.get("pact", "")),),
            )
            res.delete_cookie("pact")
            return {}
        if action in ("verify", "reset"):
            row = q(
                "SELECT u FROM codes WHERE token=? AND purpose=? AND expires>?",
                (digest(field(d, "code")), action, now()),
            ).fetchone()
            require(row, "Invalid or expired code")
            uid = row["u"]
            if action == "reset":
                s = field(d, "password", 128)
                require(len(s) >= 10, "Use 10+ characters")
                q("UPDATE users SET password=? WHERE id=?", (password(s), uid))
                q("DELETE FROM sessions WHERE u=?", (uid,))
            else:
                q("UPDATE users SET verified=1 WHERE id=?", (uid,))
            q("DELETE FROM codes WHERE u=?", (uid,))
            return {}
        email = field(d, "email", 200).lower()
        require(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email), "Invalid email")
        row = q("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if action in ("recover", "confirm"):
            check(os.getenv("SMTP_HOST"), "Email delivery is not configured", 503)
            if row:
                code = secrets.token_urlsafe(20)
                q(
                    "INSERT INTO codes VALUES(?,?,?,?)",
                    (
                        digest(code),
                        row["id"],
                        "reset" if action == "recover" else "verify",
                        now() + 900,
                    ),
                )
                msg = EmailMessage()
                msg["To"], msg["From"], msg["Subject"] = (
                    email,
                    os.environ["SMTP_USER"],
                    "Campusly • " + action,
                )
                msg.set_content("Your one-time code expires in 15 minutes.\n" + code)
                with smtplib.SMTP_SSL(
                    os.environ["SMTP_HOST"],
                    465,
                    timeout=8,
                    context=ssl.create_default_context(),
                ) as smtp:
                    smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                    smtp.send_message(msg)
            return {}
        s = field(d, "password", 128)
        if action == "register":
            require(len(s) >= 10, "Use 10+ characters")
            require(not row, "Email already registered")
            uid = q(
                "INSERT INTO users(email,password,name) VALUES(?,?,?)",
                (email, password(s), field(d, "name", 60)),
            ).lastrowid
        else:
            check(
                action == "login"
                and row
                and not row["suspended"]
                and secrets.compare_digest(
                    password(s, row["password"][:32]), row["password"]
                ),
                "Invalid login",
            )
            uid = row["id"]
        token = secrets.token_urlsafe(32)
        q("INSERT INTO sessions VALUES(?,?,?)", (digest(token), uid, now() + 2592000))
        res.set_cookie(
            "pact", token, max_age=2592000, httponly=True, samesite="lax", secure=secure
        )
        return {}


@app.websocket("/live")
async def live(ws: WebSocket):
    try:
        check(ws.headers.get("origin") == origin)
        with db() as q:
            u = user(q, ws)["id"]
    except HTTPException:
        await ws.close(code=1008)
        return
    await ws.accept()
    clients[ws] = u
    try:
        while True:
            data = await ws.receive_text()
            with db() as q:
                user(q, ws)
                q("UPDATE users SET seen=? WHERE id=?", (now(), u))
                typing = data.isascii() and data.isdigit() and len(data) <= 15
                if typing:
                    a = room(q, u, int(data))
                    typing = not blocked(q, *parties(a)) and not q("SELECT 1 FROM quiet_members WHERE u=?", (u,)).fetchone()
            if typing:
                await signal(parties(a) - {u}, "typing:" + data)
    except (WebSocketDisconnect, HTTPException):
        pass
    finally:
        clients.pop(ws, None)


async def signal(ids, msg="sync"):
    for w, i in list(clients.items()):
        if i in ids:
            try:
                await w.send_text(msg)
            except Exception:
                clients.pop(w, None)


def parties(a):
    return {a["owner"], a["c"]}


def blocked(q, u, b):
    return q(
        "SELECT 1 FROM blocks WHERE (u=? AND b=?) OR (u=? AND b=?)", (u, b, b, u)
    ).fetchone()


def room(q, u, r):
    a = q(
        "SELECT rooms.*,owner,state,terms,spaces.v FROM rooms JOIN projects ON projects.id=rooms.p LEFT JOIN spaces ON spaces.r=rooms.id WHERE rooms.id=?",
        (r,),
    ).fetchone()
    check(a and u in parties(a))
    return a


def project(q, u, p):
    a = q("SELECT * FROM projects WHERE id=?", (p,)).fetchone()
    check(
        a and (a["owner"] == u or (a["state"] != "Draft" and a["invite"] in (None, u)))
    )
    return a


def terms(d):
    require(
        isinstance(d, dict)
        and len(d) <= 28
        and all(isinstance(x, str) and len(x) <= 4000 for x in d.values())
    )
    for k in (
        "title",
        "description",
        "category",
        "deliverables",
        "deadline",
        "currency",
        "budget",
        "scope",
        "milestones",
        "ip",
        "cancellation",
        "revisions",
    ):
        field(d, k, 120 if k == "title" else 4000)
    require(d["currency"] in ("INR", "USD", "EUR", "GBP"))
    number(d["budget"])
    try:
        require(
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", d["deadline"])
            and date.fromisoformat(d["deadline"]) >= date.today(),
            "Choose a future deadline",
        )
    except ValueError:
        require(False)
    return json.dumps(d)


@app.post("/suggest")
def suggestions(req: Request, d: dict):
    from assistant_api import suggest

    with db() as q:
        u = user(q, req)["id"]
    throttle("ai" + str(u), 5)
    check(d.get("consent") is True, "Confirm permission to send this text", 403)
    return suggest(field(d, "context", 10000))


@app.get("/state")
def state(req: Request, compact_orders: bool = False):
    with db() as q:
        me = user(q, req)
        u = me["id"]

        def rows(sql, *args):
            return q(sql, args).fetchall()

        expire_offers(q)
        rooms = rows(
            """SELECT rooms.*,v,pref.folder,pref.muted,
            (projects.owner=? AND spaces.v IS NULL AND NOT coalesce(pref.accepted,0)) request,
            (SELECT json_extract(terms,'$.deadline') FROM versions WHERE id=spaces.v) due,(SELECT count(*) FROM messages m WHERE m.r=rooms.id AND m.u!=? AND m.id>coalesce(receipts.last,0)) unread,receipts.archived FROM rooms JOIN projects ON projects.id=rooms.p LEFT JOIN spaces ON rooms.id=spaces.r LEFT JOIN receipts ON receipts.r=rooms.id AND receipts.u=?
            LEFT JOIN inbox_settings pref ON pref.r=rooms.id AND pref.u=?
            WHERE owner=? OR c=? ORDER BY rooms.id DESC""",
            u,u,
            u,
            u,
            u,
            u,
        )
        projects = rows(
            """SELECT projects.*,EXISTS(SELECT 1 FROM saved WHERE saved.u=? AND saved.p=projects.id) saved,(SELECT count(*) FROM rooms WHERE p=projects.id AND status!='Discussion') proposals FROM projects WHERE owner=? OR (state!='Draft' AND (invite=? OR invite IS NULL)) OR id IN (SELECT p FROM rooms WHERE c=?) ORDER BY id DESC""",
            u,
            u,
            u,
            u,
        )
        out = dict(
            campus=campus_state(q, me, compact_orders),
            previews=rows("""SELECT listing,project FROM previews v
                LEFT JOIN listings l ON l.id=v.listing LEFT JOIN projects p ON p.id=v.project
                WHERE l.owner=? OR p.owner=?""", u, u),
            ai=bool(
                os.getenv("AI_ENDPOINT","").startswith("https://")
                and os.getenv("AI_KEY")
                and os.getenv("AI_MODEL")
            ),
            me=me,
            projects=projects,
            rooms=rooms,
            collaborators=rows(
                """SELECT id FROM users WHERE suspended=0 AND id!=?
                AND NOT EXISTS (SELECT 1 FROM blocks WHERE
                (u=? AND b=users.id) OR (b=? AND u=users.id))""", u, u, u
            ),
            quiet=bool(q("SELECT 1 FROM quiet_members WHERE u=?",(u,)).fetchone()),
            people=rows(
                """SELECT id,name,verified,profile,CASE WHEN NOT EXISTS
                (SELECT 1 FROM quiet_members WHERE u=users.id) AND NOT EXISTS
                (SELECT 1 FROM blocks WHERE (u=users.id AND b=?) OR (b=users.id AND u=?))
                THEN seen END seen FROM users WHERE suspended=0""",u,u
            ),
            reviews=rows("SELECT * FROM reviews"),
            blocks=rows("SELECT b FROM blocks WHERE u=?", u),
            events=rows("""SELECT e.*,(SELECT group_concat(l) FROM search_hits WHERE event=e.id AND u=e.u) hits
                          FROM events e WHERE u=? ORDER BY id DESC LIMIT 150""", u),
            alerts=q("SELECT frequency,start,finish FROM alert_settings WHERE u=?",(u,)).fetchone(),
            payments=rows(
                "SELECT payments.*,json_extract(versions.terms,'$.currency') currency FROM payments JOIN versions ON versions.id=payments.v JOIN rooms ON payments.r=rooms.id JOIN projects ON projects.id=rooms.p WHERE owner=? OR c=?",
                u,
                u,
            ),
            mail=bool(os.getenv("SMTP_HOST")),
            stripe=sandbox.enabled(),
        )
        passport.directory(q,out,u)
        out["roles"] = teams.openings(q,u)
        out["groups"] = rows(
            "SELECT spaces.r,(SELECT count(*) FROM team_messages t WHERE t.r=spaces.r AND t.u!=? AND t.id>coalesce((SELECT last FROM channel_reads WHERE kind='team' AND channel=spaces.r AND u=?),0)) unread,json_extract(versions.terms,'$.title') title FROM spaces JOIN versions ON versions.id=spaces.v JOIN rooms ON rooms.id=spaces.r JOIN projects ON projects.id=spaces.p WHERE projects.owner=? OR rooms.c=? OR spaces.r IN (SELECT team.r FROM team WHERE team.u=?)",
            u,u,
            u,
            u,
            u,
        )
        if me["admin"]:
            out["admin"] = dict(
                count=rows("SELECT count(*) n FROM projects")[0]["n"],
                users=rows("SELECT id,name,suspended,verified FROM users"),
                reports=rows("""SELECT r.*,c.d rental FROM reports r
                    LEFT JOIN rental_cases c ON c.report=r.id"""),
                audit=rows("SELECT * FROM audit ORDER BY id DESC LIMIT 100"),
                commission=rows("SELECT commission FROM config")[0]["commission"],
                transactions=rows("SELECT id,amount,state,fee FROM payments"),
            )
        return out


@app.get("/room/{r}")
def detail(r: int, req: Request, before: int = 0):
    with db() as q:
        u = user(q, req)["id"]
        a = room(q, u, r)

        require(0 <= before < 2**63)
        history = q("""SELECT *,EXISTS(SELECT 1 FROM starred_messages WHERE m=messages.id AND u=?) starred
                       FROM messages WHERE r=? AND (?=0 OR id<?)
                       ORDER BY id DESC LIMIT 51""", (u,r,before,before)).fetchall()
        page = dict(messages=history[:50][::-1],more=len(history)>50)
        if before:
            return page
        expire_offers(q)
        note = q("SELECT body FROM negotiation_notes WHERE r=? AND u=?", (r,u)).fetchone()

        def rows(table, fields="*"):
            return q(
                f"SELECT {fields} FROM {table} WHERE r=? ORDER BY rowid", (r,)
            ).fetchall()

        return dict(
            **page,
            highlights=q("""SELECT m.id,m.body,m.pin,m.created,f.u IS NOT NULL starred
                            FROM messages m LEFT JOIN starred_messages f ON f.m=m.id AND f.u=?
                            WHERE m.r=? AND m.body!='' AND (m.pin OR f.u IS NOT NULL)
                            ORDER BY m.id DESC""",(u,r)).fetchall(),
            note=note["body"] if note else "",
            versions=q("""SELECT v.*,e.deadline expires FROM versions v
                          LEFT JOIN offer_limits e ON e.v=v.id WHERE v.r=? ORDER BY v.id""", (r,)).fetchall(),
            approvals=q(
                "SELECT approvals.* FROM approvals JOIN versions ON v=id WHERE r=?",
                (r,),
            ).fetchall(),
            files=rows("files", "id,name,u,created"),
            receipts=rows("receipts"),
            tasks=studio.board(q,r),
            reactions=q(
                "SELECT reactions.* FROM reactions JOIN messages ON m=id WHERE r=?",
                (r,),
            ).fetchall(),
            timeline=q(
                "SELECT * FROM events WHERE r=? AND u=? ORDER BY id DESC", (r, u)
            ).fetchall(),
        )


@app.get("/refs/{p}")
def refs(p: int, req: Request):
    with db() as q:
        project(q, user(q, req)["id"], p)
        return q("SELECT id,name FROM files WHERE p=? AND r IS NULL", (p,)).fetchall()


def upload_content_matches(name: str, data: bytes) -> bool:
    """Basic format screening, not malware detection or full parsing."""
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        return data.startswith(b"%PDF-")
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".webm":
        return data.startswith(b"\x1a\x45\xdf\xa3")
    if ext == ".mp4":
        return len(data) >= 16 and data[4:8] == b"ftyp" and 16 <= int.from_bytes(data[:4], "big") <= len(data)
    if ext == ".txt":
        try:
            decoded = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return False
        return bool(decoded) and all(c.isprintable() or c in "\r\n\t" for c in decoded)
    return False


def storage_usage(q, u):
    row = q("SELECT count(*) n, coalesce(sum(length(content)),0) bytes FROM files WHERE u=?", (u,)).fetchone()
    return dict(files=row["n"], bytes=row["bytes"], max_files=100, max_bytes=100000000)


def enforce_storage_quota(q, u, size):
    usage = storage_usage(q, u)
    check(usage["files"] < usage["max_files"] and usage["bytes"] + size <= usage["max_bytes"],
          "Storage quota exceeded", 413)


@app.get("/storage")
def storage(req: Request):
    with db() as q:
        return storage_usage(q, user(q, req)["id"])


@app.post("/file/{kind}/{i}")
async def upload(kind: str, i: int, file: UploadFile, req: Request):
    require(kind in ("room", "project"), "Unknown upload category")
    data = await file.read(5000001)
    name = os.path.basename(file.filename or "")
    require(
        0 < len(data) <= 5000000
        and re.fullmatch(r"[\w .()-]{1,100}\.(pdf|png|jpe?g|txt|webm|mp4)", name, re.I),
        "Choose a PDF, PNG, JPG, TXT, WebM or MP4 up to 5 MB with a simple filename",
    )
    require(upload_content_matches(name, data), "File content does not match its extension")
    with db() as q:
        u = user(q, req)["id"]
        throttle(str(u) + "file", 10)
        ids = {u}
        if kind == "room":
            a = room(q, u, i)
            ids = parties(a)
            check(not blocked(q, *ids))
            p, r = a["p"], i
            notify(q, ids, r, "Shared " + name)
        else:
            a = project(q, u, i)
            check(
                a["owner"] == u
                and a["state"] in ("Draft", "Published")
                and not q("SELECT 1 FROM rooms WHERE p=?", (i,)).fetchone()
            )
            p, r = i, None
        enforce_storage_quota(q, u, len(data))
        q(
            "INSERT INTO files(p,r,u,name,content,created) VALUES(?,?,?,?,?,?)",
            (p, r, u, name, data, now()),
        )
    await signal(ids)
    return {}


@app.get("/download/{i}")
def download(i: int, req: Request):
    from urllib.parse import quote

    with db() as q:
        u = user(q, req)["id"]
        f = q("SELECT p,r,name FROM files WHERE id=?", (i,)).fetchone()
        check(f)
        if f["r"]:
            room(q, u, f["r"])
        else:
            project(q, u, f["p"])
        return Response(
            q("SELECT content FROM files WHERE id=?", (i,)).fetchone()["content"],
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": "attachment; filename*=UTF-8''"
                + quote(f["name"]),
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )


def notify(q, ids, r, body):
    for i in ids:
        q("INSERT INTO events(r,u,body,created) VALUES(?,?,?,?)", (r, i, body, now()))


@app.post("/do/{action}")
async def execute(action: str, d: dict, req: Request):
    with db() as q:
        me = user(q, req)
        u = me["id"]
        throttle(str(u) + "act", 180)
        ids = {u}
        p, r = d.get("p"), d.get("r")
        require(
            all(
                i is None or (type(i) == int and 0 <= i < 2**63)
                for i in [p, r, d.get("id"), d.get("v"), d.get("reply")]
            )
        )
        result = {}
        if action == "quiet":
            require(type(d.get("hide")) is bool)
            if d["hide"]:
                q("INSERT OR IGNORE INTO quiet_members VALUES(?)",(u,))
            else:
                q("DELETE FROM quiet_members WHERE u=?",(u,))
            ids.update(clients.values())
        elif action == "profile":
            profile = d.get("profile", {})
            require(
                isinstance(profile, dict)
                and all(isinstance(x, str) and len(x) < 2000 for x in profile.values())
            )
            q(
                "UPDATE users SET name=?,profile=? WHERE id=?",
                (field(d, "name", 60), json.dumps(profile), u),
            )
        elif action == "preview":
            i = number(d.get("id"))
            kind = d.get("kind")
            require(kind in ("project", "listing") and type(d.get("public")) is bool)
            day = date.today().isoformat()
            if kind == "project":
                entry = q(
                    """SELECT json_extract(terms,'$.title') title FROM projects
                    WHERE id=? AND owner=? AND state='Published' AND invite IS NULL
                    AND json_extract(terms,'$.deadline')>=?""", (i, u, day)
                ).fetchone()
            else:
                entry = q(
                    """SELECT title,kind FROM listings WHERE id=? AND owner=?
                    AND hidden=0 AND state='Open' AND expires>=?""", (i, u, day)
                ).fetchone()
                check(entry and entry["kind"] in showcase.KINDS)
            check(entry)
            if d["public"]:
                check(entry["title"] == d.get("title"), "Review the current title", 409)
                q(f"INSERT OR IGNORE INTO previews({kind}) VALUES(?)", (i,))
            else:
                q(f"DELETE FROM previews WHERE {kind}=?", (i,))
        elif action == "seen":
            q("UPDATE events SET seen=1 WHERE u=?", (u,))
        elif action in ("block", "report"):
            target = number(d.get("id"))
            check(
                target != u
                and q("SELECT 1 FROM users WHERE id=?", (target,)).fetchone()
            )
            if action == "block":
                if not q("DELETE FROM blocks WHERE u=? AND b=?", (u, target)).rowcount:
                    q("INSERT INTO blocks VALUES(?,?)", (u, target))
            else:
                q(
                    "INSERT INTO reports(u,target,body,status) VALUES(?,?,?,'Open')",
                    (u, target, field(d, "body")),
                )
        elif action in ("suspend", "commission", "resolve", "badge"):
            check(me["admin"])
            i = d.get("id")
            if action == "commission":
                require(i is not None and 0 <= i <= 30)
                q("UPDATE config SET commission=?", (i,))
            elif action == "resolve":
                report = q(
                    "SELECT * FROM reports WHERE id=? AND status='Open'", (i,)
                ).fetchone()
                check(report)
                reason = field(d, "body")
                q("UPDATE reports SET status=? WHERE id=?", ("Resolved • " + reason, i))
                case = q("SELECT d FROM rental_cases WHERE report=?", (i,)).fetchone()
                if case:
                    ids = {report["u"], report["target"]}
                    notify(q, ids, None, f"Rental #{case['d']} resolved · " + reason)
                if report["r"]:
                    r = report["r"]
                    a = room(q, report["u"], r)
                    ids = parties(a)
                    q(
                        "UPDATE projects SET state='In progress' WHERE id=? AND state='Disputed'",
                        (a["p"],),
                    )
                    notify(q, ids, r, "Resolution • " + reason)
            elif action == "badge":
                q("UPDATE users SET verified=1-verified WHERE id=?", (i,))
            else:
                check(u != i)
                q("UPDATE users SET suspended=1-suspended WHERE id=?", (i,))
                q("DELETE FROM sessions WHERE u=?", (i,))
        elif action in ("draft", "publish"):
            t = d.get("terms")
            require(isinstance(t, dict))
            if action == "draft":
                field(t, "title", 120)
                require(all(isinstance(x, str) for x in t.values()))
                raw = json.dumps(t)
            else:
                raw = terms(t)
            invite = number(d["invite"]) if d.get("invite") else None
            if invite:
                require(
                    invite != u
                    and q(
                        "SELECT 1 FROM users WHERE id=? AND suspended=0", (invite,)
                    ).fetchone(),
                    "Choose another member",
                )
            state = "Draft" if action == "draft" else "Published"
            if p:
                a = project(q, u, p)
                check(
                    a["owner"] == u
                    and a["state"] in ("Draft", "Published")
                    and not q("SELECT 1 FROM rooms WHERE p=?", (p,)).fetchone(),
                    "Listing locked after first discussion",
                )
                q("DELETE FROM previews WHERE project=?", (p,))
                q(
                    "UPDATE projects SET terms=?,state=?,invite=? WHERE id=?",
                    (raw, state, invite, p),
                )
            else:
                p = q(
                    "INSERT INTO projects(owner,terms,state,invite,created) VALUES(?,?,?,?,?)",
                    (u, raw, state, invite, now()),
                ).lastrowid
            result["p"] = p
            if invite and state == "Published":
                ids.add(invite)
                notify(q, [invite], None, "Private invitation • " + t["title"])
        elif action in ("save", "cancel", "discuss"):
            a = project(q, u, p)
            if action == "save":
                if not q("DELETE FROM saved WHERE u=? AND p=?", (u, p)).rowcount:
                    q("INSERT INTO saved VALUES(?,?)", (u, p))
            elif action == "cancel":
                check(a["owner"] == u and a["state"] in ("Draft", "Published"))
                if a["state"] == "Draft":
                    q("DELETE FROM files WHERE p=?", (p,))
                    q("DELETE FROM saved WHERE p=?", (p,))
                    q("DELETE FROM projects WHERE id=?", (p,))
                else:
                    q("UPDATE projects SET state='Cancelled' WHERE id=?", (p,))
                q(
                    "UPDATE versions SET status='Cancelled' WHERE status='Pending' AND r IN (SELECT id FROM rooms WHERE p=?)",
                    (p,),
                )
                q("UPDATE rooms SET status='Cancelled' WHERE p=?", (p,))
                for item in q("SELECT id,c FROM rooms WHERE p=?", (p,)).fetchall():
                    ids.add(item["c"])
                    notify(q, [item["c"]], item["id"], "Project cancelled")
            else:
                check(
                    a["owner"] != u
                    and a["state"] == "Published"
                    and not blocked(q, u, a["owner"])
                )
                require(
                    json.loads(a["terms"])["deadline"] >= date.today().isoformat(),
                    "Expired",
                )
                q("INSERT OR IGNORE INTO rooms(p,c) VALUES(?,?)", (p, u))
                r = q("SELECT id FROM rooms WHERE p=? AND c=?", (p, u)).fetchone()["id"]
                ids.add(a["owner"])
                result["r"] = r
        else:
            a = room(q, u, r)
            p = a["p"]
            ids = parties(a)
            other = next(iter(ids - {u}))
            owner = u == a["owner"]
            i = d.get("id")
            if action not in ("read", "archive", "dispute", "review") and not a["v"]:
                check(not blocked(q, u, other), "Conversation blocked")
            event = None
            if action == "private_note":
                body = d.get("body")
                require(isinstance(body,str) and len(body)<=3000)
                if body.strip():
                    q("INSERT OR REPLACE INTO negotiation_notes VALUES(?,?,?)", (r,u,body.strip()))
                else:
                    q("DELETE FROM negotiation_notes WHERE r=? AND u=?", (r,u))
                return {}
            if action in ("mute","folder","allow_chat"):
                q("INSERT OR IGNORE INTO inbox_settings(r,u) VALUES(?,?)",(r,u))
                if action == "folder":
                    folder = d.get("folder")
                    require(isinstance(folder,str) and len(folder)<=32)
                    q("UPDATE inbox_settings SET folder=? WHERE r=? AND u=?",(folder.strip(),r,u))
                elif action == "mute":
                    q("UPDATE inbox_settings SET muted=1-muted WHERE r=? AND u=?",(r,u))
                else:
                    check(owner)
                    q("UPDATE inbox_settings SET accepted=1 WHERE r=? AND u=?",(r,u))
                ids = {u}
            elif action == "star":
                check(q("SELECT 1 FROM messages WHERE r=? AND id=? AND body!=''", (r,i)).fetchone())
                if not q("DELETE FROM starred_messages WHERE m=? AND u=?", (i,u)).rowcount:
                    q("INSERT INTO starred_messages VALUES(?,?)", (i,u))
                ids = {u}
            elif action in ("read", "archive"):
                q("INSERT OR IGNORE INTO receipts(r,u,last) VALUES(?,?,0)", (r, u))
                if action == "archive":
                    q(
                        "UPDATE receipts SET archived=1-archived WHERE r=? AND u=?",
                        (r, u),
                    )
                else:
                    check(q("SELECT 1 FROM messages WHERE id=? AND r=?", (i,r)).fetchone())
                    q(
                        "UPDATE receipts SET last=max(last,?) WHERE r=? AND u=?",
                        (i or 0, r, u),
                    )
            elif action == "message":
                check(not blocked(q, u, other))
                reply = d.get("reply")
                if reply is not None:
                    check(
                        q(
                            "SELECT 1 FROM messages WHERE id=? AND r=?", (reply, r)
                        ).fetchone()
                    )
                body = field(d, "body")
                nonce = d.get("nonce")
                if nonce is not None:
                    require(isinstance(nonce,str) and re.fullmatch("[a-zA-Z0-9_-]{12,80}",nonce))
                    previous = q("""SELECT m.id,m.body,m.reply FROM message_keys k JOIN messages m
                                    ON k.m=m.id WHERE k.r=? AND k.u=? AND k.nonce=?""",
                                 (r,u,nonce)).fetchone()
                    if previous:
                        check(previous["body"] == body and previous["reply"] == reply,
                              "This send was already recorded. Refresh the room.",409)
                        return {"message":previous["id"]}
                message = q(
                    "INSERT INTO messages(r,u,body,created,reply) VALUES(?,?,?,?,?)",
                    (r, u, body, now(), reply),
                ).lastrowid
                if nonce is not None:
                    q("INSERT INTO message_keys VALUES(?,?,?,?)", (r,u,nonce,message))
                result["message"] = message
                q("UPDATE receipts SET archived=0 WHERE r=?", (r,))
                if owner:
                    q("""INSERT INTO inbox_settings(r,u,accepted) VALUES(?,?,1)
                         ON CONFLICT(r,u) DO UPDATE SET accepted=1""",(r,u))
                if not q("SELECT 1 FROM inbox_settings WHERE r=? AND u=? AND muted",(r,other)).fetchone():
                    notify(q, [other], r, "New message • " + me["name"])
            elif action in ("edit", "delete", "pin", "react"):
                m = q("SELECT * FROM messages WHERE r=? AND id=?", (r, i)).fetchone()
                check(m and m["body"] and not blocked(q, u, other))
                if action == "pin":
                    q("UPDATE messages SET pin=1-pin WHERE id=?", (i,))
                elif action == "react":
                    if not q(
                        "DELETE FROM reactions WHERE m=? AND u=?", (i, u)
                    ).rowcount:
                        q("INSERT INTO reactions VALUES(?,?,?)", (i, u, "👍"))
                else:
                    check(m["u"] == u)
                    q(
                        "UPDATE messages SET body=?,edited=1 WHERE id=?",
                        (field(d, "body") if action == "edit" else "", i),
                    )
            elif action in ("offer", "approve", "withdraw", "reject"):
                check(
                    a["state"] == "Published"
                    or (a["v"] and a["state"] in ("In progress", "Revision requested")),
                    "Terms are locked",
                )
                last = q(
                    "SELECT * FROM versions WHERE r=? ORDER BY id DESC LIMIT 1", (r,)
                ).fetchone()
                check(
                    d.get("v") == (last and last["id"]),
                    "Terms changed. Refresh and review.",
                    409,
                )
                if last and last["status"] == "Pending":
                    limit = q("SELECT deadline FROM offer_limits WHERE v=?", (last["id"],)).fetchone()
                    if limit and limit["deadline"] <= now():
                        check(action == "offer", "Proposal expired. Refresh the room.", 409)
                        expire_offers(q)
                if action == "offer":
                    hours = number(d.get("hours",72), 720)
                    check(not owner or last or a["v"])
                    raw = terms(d.get("terms"))
                    orig = json.loads(a["terms"])
                    if not a["v"]:
                        require(orig["deadline"] >= date.today().isoformat(), "Expired")
                        if orig.get("pricing") == "Fixed":
                            require(
                                all(
                                    orig[k] == d["terms"][k]
                                    for k in ("budget", "currency")
                                ),
                                "Fixed budget",
                            )
                    q(
                        "UPDATE versions SET status='Superseded' WHERE r=? AND status='Pending'",
                        (r,),
                    )
                    v = q(
                        "INSERT INTO versions(r,author,terms,created,status) VALUES(?,?,?,?,'Pending')",
                        (r, u, raw, now()),
                    ).lastrowid
                    q("INSERT INTO offer_limits VALUES(?,?)", (v, now()+3600*hours))
                    event = "New offer #" + str(v)
                    status = "Pending"
                else:
                    check(last and last["status"] == "Pending")
                    v = last["id"]
                    if action == "approve":
                        terms(json.loads(last["terms"]))
                        if not a["v"]:
                            require(
                                json.loads(a["terms"])["deadline"]
                                >= date.today().isoformat(),
                                "Expired",
                            )
                        check(
                            q(
                                "INSERT OR IGNORE INTO approvals VALUES(?,?,?,?)",
                                (v, u, now(), me["name"]),
                            ).rowcount,
                            "Already approved",
                            409,
                        )
                        status = "Pending"
                        event = me["name"] + " approved #" + str(v)
                        if (
                            q(
                                "SELECT count(*) n FROM approvals WHERE v=?", (v,)
                            ).fetchone()["n"]
                            == 2
                        ):
                            t = json.loads(last["terms"])
                            if a["v"]:
                                old = json.loads(
                                    q(
                                        "SELECT terms FROM versions WHERE id=?",
                                        (a["v"],),
                                    ).fetchone()["terms"]
                                )
                                require(
                                    t["currency"] == old["currency"]
                                    and int(t["budget"]) >= total(q, r),
                                    "Check currency and committed funds",
                                )
                                q("UPDATE spaces SET v=? WHERE r=?", (v, r))
                            else:
                                check(
                                    q(
                                        "UPDATE projects SET state='In progress' WHERE id=? AND state='Published'",
                                        (p,),
                                    ).rowcount
                                )
                                q("INSERT INTO spaces VALUES(?,?,?)", (p, r, v))
                                for b in q(
                                    "SELECT id,c FROM rooms WHERE p=? AND id!=?", (p, r)
                                ).fetchall():
                                    ids.add(b["c"])
                                    notify(
                                        q,
                                        [b["c"]],
                                        b["id"],
                                        "Another proposal selected",
                                    )
                                    q(
                                        "UPDATE rooms SET status='Closed' WHERE id=?",
                                        (b["id"],),
                                    )
                                    q(
                                        "UPDATE versions SET status='Closed' WHERE r=? AND status='Pending'",
                                        (b["id"],),
                                    )
                            status = "Agreed"
                            event = "Agreement confirmed #" + str(v)
                    else:
                        check((last["author"] == u) == (action == "withdraw"))
                        status = "Withdrawn" if action == "withdraw" else "Rejected"
                        event = status + " #" + str(v)
                    q("UPDATE versions SET status=? WHERE id=?", (status, v))
                q(
                    "UPDATE rooms SET status=? WHERE id=?",
                    ("Agreed" if a["v"] and status != "Pending" else status, r),
                )
            else:
                check(a["v"])
                state = a["state"]
                active = state in ("In progress", "Revision requested")
                if action == "task":
                    check(active)
                    result["task"] = studio.add(q,r,d,field(d,"body"),number,require)
                    event = f"Task #{result['task']} added"
                elif action == "move":
                    check(active and d.get("status") in ("To do", "Doing", "Done"))
                    studio.move(q,r,i,d["status"],check)
                    event = f"Task #{i} moved to " + d["status"]
                elif action in ("submit", "revise", "complete", "close", "dispute"):
                    new, allowed = {
                        "submit": (
                            "Submitted",
                            active and not owner and a["status"] != "Pending",
                        ),
                        "revise": (
                            "Revision requested",
                            owner and state == "Submitted",
                        ),
                        "complete": ("Completed", owner and state == "Submitted"),
                        "close": ("Closed", owner and state == "Completed"),
                        "dispute": ("Disputed", active or state == "Submitted"),
                    }[action]
                    check(allowed)
                    event = new
                    if action in ("submit", "revise", "dispute"):
                        event += " • " + field(d, "body")
                        if action == "dispute":
                            q(
                                "INSERT INTO reports(u,target,r,body,status) VALUES(?,?,?,?,'Open')",
                                (u, other, r, d["body"]),
                            )
                    q("UPDATE projects SET state=? WHERE id=?", (new, p))
                elif action == "review":
                    check(state in ("Completed", "Closed"))
                    scores = d.get("scores")
                    require(isinstance(scores, list) and len(scores) == 7)
                    require(
                        q(
                            "INSERT OR IGNORE INTO reviews VALUES(?,?,?,?,?)",
                            (
                                r,
                                u,
                                other,
                                json.dumps([number(n, 5) for n in scores]),
                                field(d, "body"),
                            ),
                        ).rowcount,
                        "Already reviewed",
                    )
                    event = "Review posted"
                elif action == "request":
                    check(not owner and state not in ("Closed", "Disputed"))
                    amount = number(d.get("amount"))
                    cap = int(
                        json.loads(
                            q(
                                "SELECT terms FROM versions WHERE id=?", (a["v"],)
                            ).fetchone()["terms"]
                        )["budget"]
                    )
                    require(amount + total(q, r) <= cap, "Exceeds remaining budget")
                    rate = q("SELECT commission FROM config").fetchone()["commission"]
                    q(
                        "INSERT INTO payments(r,v,label,amount,fee,state,created) VALUES(?,?,?,?,?,'Requested',?)",
                        (
                            r,
                            a["v"],
                            field(d, "label"),
                            amount,
                            amount * rate // 100,
                            now(),
                        ),
                    )
                    event = "Demo payment requested"
                elif action in ("pay", "refund", "return"):
                    if action == "pay":
                        check(not sandbox.enabled(), "Use the test checkout")
                    old, new, who = {
                        "pay": ("Requested", "Paid", True),
                        "refund": ("Paid", "Refund requested", True),
                        "return": ("Refund requested", "Refunded", False),
                    }[action]
                    check(
                        owner == who
                        and state != "Disputed"
                        and q(
                            "UPDATE payments SET state=? WHERE id=? AND r=? AND state=?",
                            (new, i, r, old),
                        ).rowcount
                    )
                    event = "Demo transaction #" + str(i) + " • " + new
                else:
                    require(False)
            if event:
                notify(q, parties(a), r, event)
        if action not in ("read", "seen"):
            q(
                "INSERT INTO audit(u,action,ref,created) VALUES(?,?,?,?)",
                (u, action, r or p or d.get("id"), now()),
            )
    await signal(ids)
    return result


def total(q, r):
    return q(
        "SELECT coalesce(sum(amount),0) n FROM payments WHERE r=? AND state!='Refunded'",
        (r,),
    ).fetchone()["n"]


@app.get("/pdf/{kind}/{i}")
def pdf(kind: str, i: int, req: Request):
    with db() as q:
        u = user(q, req)["id"]
        pay = None
        if kind == "invoice":
            pay = q("SELECT * FROM payments WHERE id=?", (i,)).fetchone()
            check(pay)
        v = q(
            "SELECT * FROM versions WHERE id=? AND status='Agreed'",
            (pay["v"] if pay else i,),
        ).fetchone()
        check(v)
        a = room(q, u, v["r"])
        lines = [
            "CAMPUSLY    /    "
            + ("DEMO INVOICE " + str(i) if pay else "PROJECT AGREEMENT"),
            "Agreement CA-" + str(v["id"]) + "    |    Room " + str(a["id"]),
        ]
        for row in q("SELECT * FROM approvals WHERE v=?", (v["id"],)):
            lines.append(
                ("Creator" if row["u"] == a["owner"] else "Contributor")
                + " #"
                + str(row["u"])
                + " "
                + row["name"]
                + " approved "
                + time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(row["stamp"]))
            )
        t = json.loads(v["terms"])
        if pay:
            lines += [
                pay["label"],
                t["currency"] + " " + str(pay["amount"]),
                "Fee " + str(pay["fee"]),
                pay["state"],
                "Simulation only. No funds transferred.",
            ]
        else:
            lines += [k.upper() + "   " + value for k, value in t.items() if value]
        buf = io.BytesIO()
        c = Canvas(buf, pagesize=(595, 842))
        y = 785
        for line in lines:
            for chunk in wrap(line, 70):
                if y < 55:
                    c.showPage()
                    y = 785
                c.setFont("Courier", 10)
                c.drawString(40, y, chunk)
                y -= 15
            y -= 7
        c.save()
        return Response(
            buf.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=Campusly-{kind}-{i}.pdf"
            },
        )


import identity
import showcase


@app.get("/options")
def options():
    with db() as q:
        return {"google": identity.ready(), "showcase": showcase.titles(q, date.today().isoformat())}


@app.get("/google")
def google_start(req: Request):
    throttle(req.client.host + "oauth", 20)
    return identity.begin(origin, db, now, digest)


@app.get("/google/callback")
def google_return(req: Request, code: str, state: str):
    return identity.finish(req, code, state, origin, db, now, digest)


def group(q, u, r):
    record = q(
        "SELECT projects.owner,rooms.c,projects.state FROM spaces JOIN rooms ON rooms.id=spaces.r JOIN projects ON projects.id=spaces.p WHERE spaces.r=?",
        (r,),
    ).fetchone()
    check(record)
    members = parties(record) | {
        row["u"] for row in q("SELECT u FROM team WHERE r=?", (r,))
    }
    check(u in members)
    return record, members


@app.get("/board/{r}")
def board_detail(req: Request, r: int, since: int = 0):
    with db() as q:
        u = user(q, req)["id"]
        project, ids = group(q, u, r)
        state = whiteboard.snapshot(q, r, since)
        state["writable"] = project["state"] not in ("Disputed", "Closed") and not any(
            blocked(q, u, other) for other in ids)
        return state


@app.post("/board/{r}")
async def board_write(req: Request, r: int, d: dict):
    with db() as q:
        u = user(q, req)["id"]
        throttle("board" + str(u), 120)
        project, ids = group(q, u, r)
        check(project["state"] not in ("Disputed", "Closed"))
        check(not any(blocked(q, u, other) for other in ids))
        whiteboard.write(q, r, u, project["owner"], d)
    await signal(ids, "board:" + str(r))
    return {}


@app.get("/team/{r}")
def group_detail(req: Request, r: int, before: int = 0):
    with db() as q:
        u = user(q, req)["id"]
        a, ids = group(q, u, r)
        return dict(
            state=a["state"],
            note=q("SELECT * FROM studio_notes WHERE r=?", (r,)).fetchone(),
            polls=polls.board(q, r, ids, now()),
            meetings=q("SELECT * FROM meetings WHERE r=? ORDER BY starts", (r,)).fetchall(),
            members=sorted(ids),
            creator=a["owner"],
            contributor=a["c"],
            messages=channels.page(q,"team",r,before),
        )


@app.post("/team/{r}/{action}")
async def group_action(req: Request, r: int, action: str, d: dict):
    with db() as q:
        u = user(q, req)["id"]
        throttle("group" + str(u), 60)
        a, ids = group(q, u, r)
        result = {}
        if action == "read":
            channels.read(q,"team",r,u,d.get("last"))
            return {}
        check(a["state"] not in ("Disputed", "Closed"))
        if action in ("send","notes","schedule","unschedule","poll","vote","bookPoll","closePoll"):
            check(not any(blocked(q, u, b) for b in ids))
        if action in ("poll", "vote", "bookPoll", "closePoll"):
            message = polls.change(q, r, u, a["owner"], ids, action, d, now())
            if message:
                notify(q, ids - {u}, None, message)
        elif action == "notes":
            version = d.get("version")
            current = q("SELECT version FROM studio_notes WHERE r=?", (r,)).fetchone()
            check(type(version) is int and version == (current["version"] if current else 0),
                  "Notes changed. Copy your edits and reopen the team.", 409)
            body = d.get("body")
            require(isinstance(body,str) and len(body)<=8000)
            q("INSERT OR REPLACE INTO studio_notes VALUES(?,?,?,?,?)", (r,body,version+1,u,now()))
        elif action == "schedule":
            starts = number(d.get("starts"), 4102444800)
            minutes = number(d.get("minutes"), 480)
            require(starts > now(), "Choose a future meeting")
            check(not q("""SELECT 1 FROM meetings WHERE r=? AND starts<?
                           AND starts+minutes*60>?""",(r,starts+minutes*60,starts)).fetchone(),
                  "Meeting times overlap",409)
            subject = field(d,"subject",140)
            q("INSERT INTO meetings(r,author,subject,starts,minutes) VALUES(?,?,?,?,?)",
              (r,u,subject,starts,minutes))
            notify(q,ids-{u},None,"Meeting scheduled · " + subject)
        elif action == "unschedule":
            check(q("DELETE FROM meetings WHERE r=? AND id=? AND (author=? OR ?=?) AND starts>?",
                    (r,number(d.get("id")),u,u,a["owner"],now())).rowcount)
            notify(q,ids-{u},None,"A team meeting was cancelled")
        elif action == "send":
            result["message"], fresh = channels.send(q,"team",r,u,field(d,"body"),d.get("nonce"),now())
            if not fresh:
                return result
        else:
            target = number(d.get("id"))
            check(target not in parties(a))
            if action == "add":
                check(
                    a["owner"] == u and target not in ids and not blocked(q, u, target)
                )
                check(
                    q(
                        "SELECT 1 FROM users WHERE id=? AND suspended=0", (target,)
                    ).fetchone()
                )
                q("INSERT INTO team VALUES(?,?)", (r, target))
                ids.add(target)
            else:
                check(
                    action == "remove"
                    and target in ids
                    and (u == target or u == a["owner"])
                )
                q("DELETE FROM team WHERE r=? AND u=?", (r, target))
                q("UPDATE applicants SET status='Left' WHERE u=? AND status='Accepted' AND role IN (SELECT id FROM openings WHERE r=?)",(target,r))
            q(
                "INSERT INTO audit(u,action,ref,created) VALUES(?,?,?,?)",
                (u, "team " + action, r, now()),
            )
    await signal(ids)
    return result


import sandbox


@app.post("/checkout/{i}")
def checkout(req: Request, i: int):
    check(sandbox.enabled(), "Stripe test checkout is disabled", 503)
    with db() as q:
        uid = user(q, req)["id"]
        throttle("checkout" + str(uid), 8)
        item = q(
            "SELECT payments.*,json_extract(versions.terms,'$.currency') currency FROM payments JOIN versions ON versions.id=payments.v WHERE payments.id=? AND payments.state='Requested'",
            (i,),
        ).fetchone()
        check(item)
        a = room(q, uid, item["r"])
        check(a["owner"] == uid and a["state"] != "Disputed")
    sid, url = sandbox.create(item, origin)
    with db() as q:
        q("INSERT OR IGNORE INTO checkout_sessions VALUES(?,?)", (sid, i))
    return dict(url=url)


@app.post("/stripe/webhook")
async def webhook(req: Request):
    event = sandbox.verify(await req.body(), req.headers.get("stripe-signature", ""))
    if event["type"] != "checkout.session.completed":
        return {}
    obj = event["data"]["object"]
    if obj["payment_status"] != "paid":
        return {}
    with db() as q:
        if not q(
            "INSERT OR IGNORE INTO provider_events VALUES(?,?)", (event["id"], now())
        ).rowcount:
            return {}
        item = q(
            "SELECT payments.*,json_extract(versions.terms,'$.currency') currency FROM checkout_sessions JOIN payments ON payment=payments.id JOIN versions ON versions.id=payments.v WHERE session=?",
            (obj["id"],),
        ).fetchone()
        check(
            item
            and obj["amount_total"] == 100 * item["amount"]
            and obj["currency"].upper() == item["currency"]
        )
        a = q(
            "SELECT owner,c,state FROM projects JOIN rooms ON projects.id=rooms.p WHERE rooms.id=?",
            (item["r"],),
        ).fetchone()
        check(a["state"] != "Disputed")
        if not q(
            "UPDATE payments SET state='Paid' WHERE id=? AND state='Requested'",
            (item["id"],),
        ).rowcount:
            return {}
        notify(q, parties(a), item["r"], "Stripe test checkout confirmed")
    await signal(parties(a))
    return {}


import market
import clubs
import insights
insights.install(app,db,user)
clubs.install(app,db,user,field,check,number,blocked,notify,signal,throttle)
teams.install(app,db,user,field,check,number,blocked,notify,signal,throttle,group,clients)
passport.install(app,db,user,blocked,check,origin)
campus_state=market.install(app,db,user,now,signal,notify,blocked,throttle,origin)
app.mount("/", StaticFiles(directory="web", html=True))
