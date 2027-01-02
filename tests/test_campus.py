from datetime import date
import os, tempfile, unittest, io
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image


class Exchange(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, DATABASE=self.tmp.name + "/empty.db")
        env.start()
        self.addCleanup(env.stop)
        import server

        self.s = server
        server.limits.clear()
        server.migrate()
        self.people = []
        for i, role in enumerate(
            ["Buyer", "Seller", "Provider", "Collaborator", "Moderator"], 1
        ):
            x = TestClient(server.app, headers={"X-Pact": "1"})
            self.people.append(x)
            self.assertEqual(
                x.post(
                    "/auth/register",
                    json=dict(
                        name=role,
                        email=role + "@example.test",
                        password="only-for-the-test",
                    ),
                ).status_code,
                200,
            )
        self.b, self.a, self.p, self.c, self.m = self.people
        with server.db() as q:
            q("UPDATE users SET admin=1 WHERE id=5")

    def change(self, c, action, status=200, **d):
        r = c.post("/campus/" + action, json=d)
        self.assertEqual(r.status_code, status, (action, r.text))
        return r.json()

    def post(self, c, kind, price=500, **kw):
        return self.change(
            c,
            "post",
            kind=kind,
            title=kind + " listing",
            description="Working condition",
            category="Books",
            condition="Good",
            price=price,
            expires="2099-05-05",
            **kw
        )["id"]

    def state(self, c):
        return c.get("/state").json()["campus"]

    def test_private_college_filter(self):
        i = self.post(self.a,"Sale")
        self.a.post("/do/profile",json=dict(name="Seller",profile=dict(college="Campus A")))
        filters = dict(college="Campus A")
        self.assertEqual(self.change(self.b,"search",filters=filters)["ids"],[i])
        self.a.post("/passport/settings",json=dict(layout="Skills",hidden=["Education"]))
        self.assertFalse(self.change(self.b,"search",filters=filters)["ids"])
        self.assertEqual(self.change(self.a,"search",filters=filters)["ids"],[i])

    def test_storefront(self):
        data = dict(name="Books", description="Second hand", availability="Monday", policies="Pickup")
        self.change(self.a, "store", owner=1, **data)
        self.assertEqual(self.b.get("/stores/1").status_code, 403)
        self.assertNotIn("visits", self.b.get("/stores/2").json())
        self.change(self.a, "store", **data)
        self.assertEqual(self.a.get("/stores/2").json()["visits"], 1)
        self.assertEqual(self.b.get("/stores/2/qr").headers["content-type"], "image/png")
        buf = io.BytesIO()
        Image.new("RGB", (12, 12)).save(buf, "PNG")
        for slot in ("cover", "logo"):
            path = "/file/store/image/" + slot
            self.assertEqual(self.a.post(path, files={"file": b"bad"}).status_code, 422)
            self.assertEqual(self.a.post(path, files={"file": buf.getvalue()}).status_code, 200)
            self.assertEqual(self.b.get("/stores/2/" + slot).headers["content-type"], "image/jpeg")
        self.a.post("/do/block", json={"id": 1})
        for path in ("", "/logo", "/cover", "/qr"):
            self.assertEqual(self.b.get("/stores/2" + path).status_code, 403)
        self.change(self.a, "unpublish")
        self.assertEqual(self.a.get("/stores/2").status_code, 403)
        with self.s.db() as q:
            self.assertFalse(q("SELECT * FROM store_images").fetchall())

    def test_auction(self):
        from concurrent.futures import ThreadPoolExecutor
        i = self.post(self.a, "Sale", auction_minutes=20, increment=10, reserve=510)
        def info():
            return self.b.get(f"/campus/{i}").json()["auction"]
        self.change(self.a, "bid", 403, id=i, price=500, version=0)
        self.change(self.b, "offer", 403, id=i, price=500)
        self.change(self.a, "flash", 403, id=i, price=400, minutes=5)
        def compete(c):
            return c.post("/campus/bid", json=dict(id=i, price=500, version=0)).status_code
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(compete, [self.b, self.c]))
        self.assertEqual(sorted(results), [200, 409])
        leader = [self.b, self.c][results.index(200)]
        v = info()["history"][0]["id"]
        self.change(leader, "bid", 409, id=i, price=510, version=v)
        self.change(self.a, "close", 403, id=i)
        self.change(self.p, "bid", 422, id=i, price=509, version=v)
        self.change(self.p, "bid", id=i, price=510, version=v)
        self.assertNotIn("u", info()["history"][0])
        with patch("time.time", return_value=info()["deadline"]):
            self.s.settle_due()
            self.s.settle_due()
            self.change(leader, "bid", 403, id=i, price=550, version=v)
            self.assertEqual(info()["status"], "Awaiting seller")
            deals = self.state(self.p)["deals"]
            self.assertEqual([o["price"] for o in deals], [510])
            with self.s.db() as q:
                self.assertEqual(len(q("SELECT * FROM events WHERE u=3 AND body LIKE 'You won%'").fetchall()), 1)
            self.change(self.a, "accept", id=i, deal=deals[0]["id"])
            self.change(self.p, "cancel", id=i, deal=deals[0]["id"])
            self.assertEqual(info()["status"], "Cancelled")
            self.change(self.a, "relist", 403, id=i, expires="2099-05-05")

    def test_reserve(self):
        i = self.post(self.a, "Sale", auction_minutes=20, increment=10, reserve=600)
        self.change(self.b, "bid", id=i, price=500, version=0)
        with self.s.db() as q:
            q("UPDATE auctions SET deadline=0")
        self.assertFalse(self.state(self.b)["deals"])
        self.assertEqual(self.b.get(f"/campus/{i}").json()["auction"]["status"], "Reserve not met")

    def test_reply_estimate(self):
        i = self.post(self.a, "Sale")
        for n, c in enumerate([self.b, self.c, self.p], 1):
            self.assertIsNone(self.b.get(f"/campus/{i}").json()["response_hours"])
            j = self.change(c, "offer", id=i, price=500, note="Pickup")["deal"]
            with patch("time.time", return_value=self.s.now()+3600*n):
                self.change(self.a, "talk", id=i, deal=j, body="Private")
            with patch("time.time", return_value=self.s.now()+18000):
                self.change(self.a, "talk", id=i, deal=j, body="Follow-up")
        self.assertEqual(self.b.get(f"/campus/{i}").json()["response_hours"], 2)

    def test_order(self):
        b, a, c = self.b, self.a, self.c
        i = self.post(a, "Sale")
        image = io.BytesIO()
        Image.new("RGB", (20, 20), "blue").save(image, "PNG")
        self.assertEqual(
            b.post(
                "/file/listing/photo/1", files={"file": ("a.png", image.getvalue())}
            ).status_code,
            403,
        )
        self.assertEqual(
            a.post(
                "/file/listing/photo/1", files={"file": ("a.png", image.getvalue())}
            ).status_code,
            200,
        )
        self.assertEqual(b.get("/picture/1").headers["content-type"], "image/jpeg")
        self.assertTrue(b.get("/share/1").content.startswith(b"\x89PNG"))
        self.change(b, "save", id=i)
        self.change(a, "price", id=i, price=450)
        self.assertIn("Price dropped", b.get("/state").json()["events"][0]["body"])
        self.change(b, "offer", id=i, price=410, note="Library")
        self.change(c, "offer", id=i, price=420, note="Gate")
        self.change(b, "accept", 403, id=i, deal=1)
        self.change(a, "accept", id=i, deal=1)
        self.change(a, "accept", 403, id=i, deal=2)
        msg = dict(id=i,deal=1,body="Private",nonce="order_retry_1234")
        ack = self.change(a,"talk",**msg)
        self.assertEqual(self.change(a,"talk",**msg),ack)
        self.assertEqual(self.state(b)["deals"][0]["unread"],1)
        self.change(b,"thread_read",id=i,deal=1,last=ack["message"])
        self.assertEqual(self.state(b)["deals"][0]["unread"],0)
        self.assertEqual(c.get("/thread/1").status_code, 403)
        self.assertEqual(b.get("/thread/1").json()[0]["body"], "Private")
        self.change(a, "confirm", id=i, deal=1)
        self.change(a, "confirm", 403, id=i, deal=1)
        self.change(b, "confirm", id=i, deal=1)
        self.assertEqual(self.state(a)["items"][0]["state"], "Sold")
        b.post("/auth/logout", json={})
        self.assertEqual(b.get("/picture/1").status_code, 401)
        b.post(
            "/auth/login",
            json={"email": "Buyer@example.test", "password": "only-for-the-test"},
        )
        self.assertEqual(self.state(b)["deals"][0]["stage"], "Completed")
        self.assertEqual(self.state(b)["items"][0]["saved"], 1)

    def test_rental_calendar(self):
        from concurrent.futures import ThreadPoolExecutor
        i = self.post(self.a, "Rental", hourly=50, pricing="Fixed")
        def offer(c, first, last, status=200):
            return self.change(c, "offer", status, id=i, price=500, note="Campus",
                               starts="2099-01-01", ends="2099-01-01",
                               unit="Hour", pickup_hour=first, return_hour=last)
        one = offer(self.b, 9, 12)["deal"]
        two = offer(self.c, 10, 12)["deal"]
        def approve(d):
            return self.a.post("/campus/accept", json=dict(id=i, deal=d)).status_code
        with ThreadPoolExecutor(2) as pool:
            result = list(pool.map(approve, [one,two]))
        self.assertEqual(sorted(result), [200,409])
        winner = [one,two][result.index(200)]
        self.assertEqual(self.state(self.b)["deals"][0]["price"], 150)
        offer(self.p, 11, 13, 409)
        third = offer(self.p, 12, 15)["deal"]
        self.change(self.a, "accept", id=i, deal=third)
        self.change(self.a, "confirm", 422, id=i, deal=third)
        self.change(self.a, "close", 409, id=i)
        self.change(self.a, "blackout", 409, id=i, starts="2099-01-01", ends="2099-01-02")
        self.change(self.a, "blackout", id=i, starts="2099-01-02", ends="2099-01-02")
        cal = self.b.get(f"/campus/{i}").json()["calendar"]
        self.assertEqual(len(cal), 3)
        self.assertNotIn("u", cal[0])
        self.change(self.b, "unblock_date", 403, id=i, block=1)
        self.change(self.a, "unblock_date", id=i, block=1)
        self.change(self.a, "cancel", id=i, deal=winner)
        with self.s.db() as q:
            q("UPDATE rental_terms SET until_at='2000-01-01T00:00' WHERE d=?", (third,))
        self.assertEqual(self.state(self.p)["deals"][0]["stage"], "Expired")
        self.change(self.p, "offer", id=i, note="Days", starts="2099-01-01", ends="2099-01-02", price=500)
        self.assertEqual(self.state(self.p)["deals"][0]["price"], 1000)

    def test_return_case(self):
        i = self.post(self.a, "Rental")
        today = date.today().isoformat()
        j = self.change(self.b,"offer",id=i,price=500,note="Camera",starts=today,ends=today)["deal"]
        data = dict(id=i,deal=j)
        self.change(self.a,"accept",**data)
        for c in (self.a,self.b):
            self.change(c,"confirm",**data)
        self.s.settle_due()
        self.s.settle_due()
        with self.s.db() as q:
            self.assertEqual(len(q("SELECT * FROM events WHERE body LIKE 'Rental return due%'").fetchall()),2)
        buf = io.BytesIO()
        Image.new("RGB",(20,20)).save(buf,"PNG")
        def upload(c):
            return c.post(f"/file/rental/proof/{j}",files={"file":buf.getvalue()}).status_code
        self.assertEqual(upload(self.c),403)
        self.assertEqual(upload(self.b),200)
        path = f"/proof/{j}/1"
        self.assertEqual(self.c.get(path).status_code,403)
        self.assertEqual(self.m.get(path).status_code,403)
        self.assertEqual(self.a.get(path).status_code,200)
        self.change(self.b,"return",body="Scratch",**data)
        self.change(self.a,"damage",body="Inspect scratch",**data)
        self.change(self.a,"damage",409,body="Duplicate",**data)
        self.change(self.b,"confirm",409,**data)
        self.assertEqual(self.m.get(path).status_code,200)
        report = self.m.get("/state").json()["admin"]["reports"][0]
        self.assertEqual(report["rental"], j)
        self.assertEqual(self.m.post("/do/resolve",json=dict(id=report["id"],body="Resolved")).status_code,200)
        self.assertEqual(self.m.get(path).status_code,403)
        for c in (self.a,self.b):
            self.change(c,"confirm",**data)
        self.assertEqual(upload(self.b),403)

    def test_service_packages(self):
        fields = {}
        for n, tier in enumerate(["basic","standard","premium","custom"],1):
            if n > 1:
                fields[tier] = str(n*500)
            fields.update({tier+"_delivery":f"{n} days",tier+"_scope":tier+" work",
                           tier+"_revisions":str(n),tier+"_extra":"Source files",tier+"_fee":"90"})
        i = self.post(self.a, "Service", **fields)
        data = dict(id=i,package="Premium",extra="Yes",note="Design",price=1590)
        self.change(self.b,"offer",409,**dict(data,price=500))
        self.change(self.b,"offer",422,**dict(data,package="Unknown"))
        for tier, price in [("Basic",590),("Standard",1090),("Custom",2090)]:
            j = self.change(self.b,"offer",**dict(data,package=tier,price=price))["deal"]
            self.change(self.b,"cancel",id=i,deal=j)
        j = self.change(self.b,"offer",**data)["deal"]
        self.change(self.a,"price",id=i,price=300)
        self.change(self.a,"accept",id=i,deal=j)
        checkout = dict(id=i,deal=j,price=1)
        self.change(self.a,"demo_service",403,**checkout)
        self.change(self.p,"demo_service",403,**checkout)
        self.change(self.b,"demo_service",**checkout)
        self.change(self.b,"demo_service",409,**checkout)
        import json
        o = self.state(self.a)["deals"][0]
        self.assertEqual(o["demo_amount"],1590)
        self.assertEqual(json.loads(o["service_terms"])["scope"],"premium work")

    def test_modes(self):
        b = self.b
        for kind in ["Wanted", "Service", "Rental", "Skill swap", "Exchange", "Found"]:
            with self.subTest(kind=kind):
                a = self.p if kind == "Service" else self.a
                free = kind in ("Exchange", "Found", "Skill swap")
                i = self.post(a, kind, 0 if free else 500)
                d = self.change(
                    b,
                    "offer",
                    id=i,
                    note="Campus gate",
                    starts=date.today().isoformat(),
                    ends=date.today().isoformat(),
                    price=0 if free else 400,
                )["deal"]
                if kind == "Wanted":
                    self.assertEqual(self.state(a)["deals"][0]["note"], "Campus gate")
                self.change(a, "accept", id=i, deal=d)
                self.change(b, "review", 403, id=i, deal=d, stars=4, body="early")
                for x in [a, b]:
                    self.change(x, "confirm", id=i, deal=d)
                if kind == "Rental":
                    self.assertEqual(self.state(b)["deals"][0]["stage"], "Borrowed")
                    self.change(b, "return", id=i, deal=d, body="Good")
                    for x in [b, a]:
                        self.change(x, "confirm", id=i, deal=d)
                self.change(b, "review", id=i, deal=d, stars=4, body="Helpful")
                self.assertEqual(self.state(a)["deals"][0]["stars"], 4)
                self.assertEqual(self.state(a)["deals"][0]["stage"], "Completed")

    def test_weekly_visibility(self):
        import activity
        from datetime import datetime
        self.change(self.b,"settings",searches=["listing"])
        self.change(self.b,"alerts",frequency="Weekly")
        i=self.post(self.a,"Sale")
        j=self.post(self.a,"Rental")
        self.change(self.m,"hide",id=i)
        with self.s.db() as q:
            q("UPDATE listings SET expires='2000-01-01' WHERE id=?",(j,))
            due=q("SELECT max(due) t FROM search_hits").fetchone()["t"]
            self.assertEqual(datetime.fromtimestamp(due).weekday(),0)
            self.assertFalse(activity.flush(q,due,self.s.blocked))
            self.assertFalse(q("SELECT * FROM search_hits").fetchall())

    def test_search_alerts(self):
        import activity
        from datetime import datetime
        self.change(self.b,"settings",searches=["listing under ₹600","listing"])
        self.change(self.b,"alerts",frequency="Daily",start=22,finish=9)
        self.post(self.a,"Sale")
        self.post(self.a,"Rental")
        with self.s.db() as q:
            due=q("SELECT max(due) t FROM search_hits").fetchone()["t"]
            self.assertEqual(datetime.fromtimestamp(due).hour,9)
            self.assertFalse(activity.flush(q,due-1,self.s.blocked))
            self.assertEqual(activity.flush(q,due,self.s.blocked),{1})
            self.assertFalse(activity.flush(q,due,self.s.blocked))
        events=self.b.get("/state").json()["events"]
        self.assertEqual(len(events),1)
        self.assertEqual(set(events[0]["hits"].split(",")),{"1","2"})
        self.change(self.b,"alerts",frequency="Off")
        self.post(self.c,"Sale")
        self.assertEqual(len(self.b.get("/state").json()["events"]),1)

    def test_matching(self):
        self.change(self.b,"follow",id=2)
        self.a.post("/do/profile",json=dict(name="Seller",profile=dict(college="Campus A")))
        self.change(self.a,"store",name="Shop",description="Books",availability="Today",policies="Pickup")
        i=self.post(self.a,"Wanted",identity="Hide my name",request_kind="Rental only")
        self.assertFalse(self.b.get("/state").json()["events"])
        self.assertIsNone(self.state(self.b)["items"][0]["owner"])
        self.assertEqual(self.state(self.m)["items"][0]["owner"],2)
        self.assertFalse(self.change(self.b,"search",filters=dict(college="Campus A"))["ids"])
        self.assertFalse(self.b.get(f"/campus/{i}").json()["store"])
        self.change(self.b,"offer",403,id=i,note="Hello",price=300)
        self.change(self.a,"comment",403,id=i,body="Hello")
        self.post(self.b,"Sale")
        rental=self.post(self.c,"Rental")
        self.assertEqual(self.a.get(f"/campus/{i}").json()["matches"],[rental])
        self.assertFalse(self.b.get(f"/campus/{i}").json()["matches"])
        lost=self.post(self.a,"Lost",0)
        found=self.post(self.p,"Found",0)
        self.assertEqual(self.a.get(f"/campus/{lost}").json()["matches"],[found])

    def test_pickup_query_count(self):
        with self.s.db() as q:
            def snapshot(user):
                queries = []
                def counted(sql, *args):
                    queries.append(sql)
                    return q(sql, *args)
                orders = self.s.campus_state(counted, dict(id=user, admin=0))["deals"]
                return len(queries), {o["id"]: o for o in orders}

            baseline, _ = snapshot(1)
            for i in range(1, 101):
                q("""INSERT INTO listings(owner,kind,title,description,category,price,details,expires,created)
                     VALUES(2,'Sale','Book','New','Books',300,'{}','2099-01-01',1)""")
                stage = "Completed" if i == 1 else "Booked" if i % 2 else "Reserved"
                q("INSERT INTO deals(l,u,price,stage) VALUES(?,1,300,?)", (i,stage))
                if i != 2:
                    expiry = self.s.now() + (60 if i != 3 else -60)
                    q("INSERT INTO pickups VALUES(?,2,'Hall','2099-01-01T18:00',1,'Agreed',?,?)",
                      (i,str(i),expiry))
            count, buyer = snapshot(1)
            self.assertEqual(count, baseline)
            self.assertEqual(len(buyer), 100)
            self.assertNotIn("pickup", buyer[1])
            self.assertIsNone(buyer[2]["pickup"])
            self.assertIsNone(buyer[3]["pickup"]["code"])
            self.assertEqual(buyer[4]["pickup"]["code"], "4")
            _, seller = snapshot(2)
            self.assertNotIn("pickup_json", seller[4])
            self.assertIsNone(seller[4]["pickup"]["code"])
            self.assertFalse(snapshot(3)[1])

        import json

        compact = self.b.get("/state?compact_orders=true").json()["campus"]["deals"]
        self.assertEqual([o["id"] for o in compact], list(range(100, 0, -1)))
        for summary in compact:
            full = buyer[summary["id"]]
            for key in ("id", "l", "u", "owner", "title", "price", "kind", "stage", "unread"):
                self.assertEqual(summary[key], full[key])
            self.assertEqual(summary.get("pickup"), {"place": "Hall"} if full.get("pickup") else None)
        self.assertLess(len(json.dumps(compact)), len(json.dumps(list(buyer.values()))) / 2)
        path = "/thread/4?detail=true"
        self.assertEqual(self.c.get(path).status_code, 403)
        self.assertEqual(self.b.get("/thread/999?detail=true").status_code, 403)
        self.assertEqual(self.b.get(path).json()["order"], buyer[4])
        self.assertEqual(self.a.get(path).json()["order"], seller[4])
        self.assertEqual(self.b.get(path).json()["messages"], self.b.get("/thread/4").json())
        self.assertIsNone(self.b.get("/thread/3?detail=true").json()["order"]["pickup"]["code"])

    def test_pickup_schedule(self):
        def agenda(client):
            return client.get("/pickups").json()

        self.assertEqual(agenda(self.a), [])
        for day in ("03", "01"):
            listing = self.post(self.a, "Sale")
            deal = self.change(self.b, "offer", id=listing, price=300, note="Gate")["deal"]
            data = dict(id=listing, deal=deal)
            self.change(self.a, "accept", **data)
            self.change(self.a, "meet", **data, place="Library", meeting=f"2099-01-{day}T12:00")
        self.assertEqual([x["id"] for x in agenda(self.a)], [2, 1])
        self.assertFalse(agenda(self.a)[0]["needs_reply"])
        self.assertTrue(agenda(self.b)[0]["needs_reply"])
        self.assertEqual(agenda(self.c), [])
        self.change(self.b, "agree", **data, version=1)
        self.change(self.b, "issue_code", **data, version=1)
        for client in (self.a, self.b):
            first = agenda(client)[0]
            self.assertEqual(first["status"], "Agreed")
            self.assertFalse(first["needs_reply"])
            self.assertNotIn("code", first)
        self.change(self.a, "failed_pickup", **data, version=1, reason="Missed meeting")
        self.assertEqual([x["id"] for x in agenda(self.b)], [1])
        with self.s.db() as q:
            q("INSERT INTO blocks VALUES(1,2)")
        self.assertEqual(agenda(self.b), [])
        self.assertEqual(agenda(self.a), [])

    def test_pickup_calendar(self):
        listing = self.post(self.a, "Sale")
        deal = self.change(self.b, "offer", id=listing, price=300, note="Private note")["deal"]
        data = dict(id=listing, deal=deal)
        self.change(self.a, "accept", **data)
        place = "Library, Hall; B\nATTENDEE:No " + "पुणे" * 12
        self.change(self.a, "meet", **data, place=place, meeting="2099-01-01T12:00")
        path = f"/pickups/{deal}.ics?version=1"
        self.assertEqual(self.b.get(path).status_code, 409)
        self.change(self.b, "agree", **data, version=1)
        self.change(self.b, "issue_code", **data, version=1)
        code = self.state(self.b)["deals"][0]["pickup"]["code"]
        self.assertEqual(self.c.get(path).status_code, 403)
        for client in (self.a, self.b):
            event = client.get(path)
            self.assertEqual(event.status_code, 200)
            self.assertIn("text/calendar", event.headers["content-type"])
            self.assertIn("no-store", event.headers["cache-control"])
            self.assertIn("attachment", event.headers["content-disposition"])
            self.assertTrue(all(len(line) <= 75 for line in event.content.split(b"\r\n")))
            body = event.text.replace("\r\n ", "")
            self.assertIn("DTSTART:20990101T120000\r\n", body)
            self.assertIn(r"LOCATION:Library\, Hall\; B\nATTENDEE:No " + "पुणे" * 12, body)
            self.assertNotIn(code, body)
            self.assertNotIn("Private note", body)
            self.assertNotIn("VALARM", body)
        for minutes in (15, 30, 60):
            alarm = self.b.get(f"{path}&reminder={minutes}").text
            self.assertEqual(alarm.count("BEGIN:VALARM"), 1)
            self.assertIn(f"TRIGGER:-PT{minutes}M\r\n", alarm)
            self.assertIn("DESCRIPTION:Campusly pickup\r\nEND:VALARM", alarm)
            self.assertNotIn(code, alarm)
        self.assertEqual(self.c.get(path + "&reminder=15").status_code, 403)
        for invalid in (-1, 10, 999):
            self.assertEqual(self.b.get(f"{path}&reminder={invalid}").status_code, 422)
        self.change(self.a, "meet", **data, place="Gate", meeting="2099-01-02T14:30")
        self.change(self.b, "agree", **data, version=2)
        self.assertEqual(self.a.get(path).status_code, 409)
        self.assertIn("SEQUENCE:2", self.a.get(f"/pickups/{deal}.ics?version=2").text)

    def test_pickup(self):
        i=self.post(self.a,"Sale")
        j=self.change(self.b,"offer",id=i,price=300,note="Gate")["deal"]
        d=dict(id=i,deal=j)
        self.change(self.a,"accept",**d)
        for place in ("Gate","Library"):
            self.change(self.a,"meet",**d,place=place,meeting="2099-01-01T12:00")
        self.change(self.b,"agree",403,**d,version=1)
        self.change(self.a,"agree",403,**d,version=2)
        self.change(self.b,"agree",**d,version=2)
        self.change(self.b,"issue_code",**d,version=2)
        self.assertFalse(self.state(self.a)["deals"][0]["pickup"]["code"])
        code=self.state(self.b)["deals"][0]["pickup"]["code"]
        self.change(self.a,"confirm",422,**d,code="invalid")
        self.change(self.a,"confirm",**d,code=code)
        self.change(self.a,"confirm",422,**d,code=code)
        self.change(self.b,"confirm",**d)
        self.assertEqual(self.state(self.a)["deals"][0]["stage"],"Completed")
        summary=self.a.get("/insights").json()
        self.assertEqual(summary["products"][0]["interested"],1)
        self.assertEqual(summary["orders"][0]["price"],300)
        self.assertFalse(self.b.get("/insights").json()["orders"][0]["selling"])
        self.assertFalse(self.c.get("/insights").json()["orders"])

    def test_variant_batch_lifecycle(self):
        i = self.post(self.a, "Group buy", target="5", minimum=2, tiers="3:400")
        def read(who):
            return who.get(f"/campus/{i}").json()["group_order"]
        choices = [dict(qty=2, size="M", colour="Blue"), dict(qty=1, custom="A")]
        self.change(self.b, "join", id=i, lines=choices, revision=0, intent="confirm")
        self.assertEqual(read(self.c)["orders"], [])
        self.assertEqual(read(self.a)["price"], 400)
        self.change(self.b, "join", 422, id=i, lines=[dict(qty=6)], revision=1, intent="edit")
        self.change(self.b, "join", 422, id=i, lines=[None], revision=1, intent="edit")
        self.assertEqual(read(self.b)["units"], 3)
        self.change(self.b, "join", 409, id=i, intent="withdraw", revision=0)
        choices[0]["size"] = "L"
        self.change(self.b, "join", id=i, lines=choices, revision=1, intent="edit")
        self.change(self.a, "finalize_group", 409, id=i, units=3, revision=1)
        self.change(self.a, "finalize_group", 409, id=i, units=3)
        line = read(self.a)["orders"][0]
        self.assertEqual(line["size"], "L")
        def step(who, stage, status=200):
            self.change(who, "fulfill_group", status, id=i, line=line["id"], stage=stage)
        step(self.a, "Packed", 409)
        self.change(self.a, "finalize_group", id=i, units=3, revision=2)
        step(self.b, "Collected", 409)
        step(self.b, "Packed", 403)
        step(self.a, "Packed")
        step(self.a, "Packed", 409)
        step(self.c, "Collected", 403)
        step(self.b, "Collected")
        self.assertEqual([o["stage"] for o in read(self.a)["orders"]], ["Collected","Queued"])
        self.assertEqual(read(self.c)["orders"], [])

    def test_group_capacity_race(self):
        from concurrent.futures import ThreadPoolExecutor
        i = self.post(self.a, "Group buy", target="3")
        def join(client):
            return client.post("/campus/join", json=dict(id=i, intent="confirm",
                revision=0, lines=[dict(qty=2)])).status_code
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(join,[self.b,self.c])), [200,409])
        group = self.a.get(f"/campus/{i}").json()["group_order"]
        self.assertEqual(group["units"], 2)
        self.change(self.people[group["orders"][0]["u"]-1], "join", id=i,
                    intent="withdraw", revision=1)
        self.assertEqual(self.a.get(f"/campus/{i}").json()["group_order"]["orders"], [])

    def test_group_orders(self):
        i=self.post(self.a,"Group buy",target="8",minimum=3,tiers="3:400\n6:300")
        self.change(self.b,"join",id=i,qty=2,custom="=test",size="L",colour="Blue",intent="confirm")
        self.change(self.b,"join",409,id=i,qty=2,intent="confirm")
        self.change(self.a,"finalize_group",409,id=i,units=2)
        self.change(self.c,"join",id=i,qty=4)
        def read(client):
            return client.get(f"/campus/{i}").json()["group_order"]
        self.assertEqual(len(read(self.c)["orders"]),1)
        self.assertEqual(read(self.a)["orders"][0]["size"],"L")
        self.assertEqual(read(self.b)["price"],300)
        self.change(self.b,"finalize_group",403,id=i,units=6)
        self.change(self.a,"finalize_group",409,id=i,units=4)
        self.change(self.a,"finalize_group",id=i,units=6)
        self.change(self.b,"join",422,id=i)
        self.assertTrue(read(self.b)["final"])

    def test_club(self):
        i=self.a.post("/clubs/request",json=dict(name="Robotics",about="Build",committee="Team")).json()["id"]
        def change(client,op,status=200,**kw):
            r=client.post("/clubs/"+op,json=dict(id=i,**kw))
            self.assertEqual(r.status_code,status,r.text)
        def read(client):
            return client.get("/clubs").json()
        self.assertFalse(read(self.b))
        change(self.a,"approve",403)
        change(self.b,"apply",403,role="Volunteer")
        change(self.m,"approve")
        change(self.b,"apply",role="Volunteer")
        change(self.c,"accept",403,member=1)
        change(self.a,"document",403,link="javascript:void(0)")
        change(self.a,"document",link="https://example.test/guide")
        self.assertFalse(read(self.b)[0]["document"])
        change(self.a,"accept",member=1)
        self.assertTrue(read(self.b)[0]["document"])
        self.assertNotIn("members",read(self.c)[0])
        self.change(self.c,"post",403,kind="Post",title="Fake",category="Club",description="Test",
                    expires="2099-05-05",club=i)
        post=self.post(self.a,"Post",0,club=i)
        self.assertEqual(read(self.c)[0]["posts"],[post])
        change(self.a,"remove",member=1)
        self.assertFalse(read(self.b)[0]["document"])
        change(self.m,"revoke")
        self.assertFalse(read(self.b))
        change(self.a,"document",403,link="")

    def test_radar(self):
        i = self.post(self.a,"Post",0,poll="Morning\nEvening")
        for choice in (0,1):
            self.change(self.b,"vote",id=i,choice=choice)
        self.change(self.b,"vote",422,id=i,choice=2)
        self.assertEqual(self.c.get(f"/campus/{i}").json()["votes"],[dict(choice=1,n=1,mine=0)])
        today = date.today().isoformat()
        i = self.change(self.a,"post",kind="Opportunity",title="Workshop",category="Design",
                        description="Design workshop",event_date=today,expires=today)["id"]
        self.change(self.b,"register_event",id=i)
        self.change(self.b,"register_event",409,id=i)
        self.assertFalse(self.c.get(f"/campus/{i}").json()["registrations"])
        self.change(self.c,"attend",403,id=i,member=1)
        self.change(self.a,"attend",id=i,member=1)
        self.change(self.b,"leave_event",403,id=i)
        self.assertTrue(self.b.get(f"/campus/{i}").json()["registrations"][0]["attended"])

    def test_community(self):
        b, a, c, m = self.b, self.a, self.c, self.m
        self.change(b, "follow", id=2)
        i = self.post(a, "Group buy", target="3")
        self.change(c, "join", id=i, qty=2)
        self.change(b, "join", 422, id=i, qty=2)
        self.assertEqual(len(a.get("/campus/1").json()["members"]), 1)
        self.assertFalse(b.get("/campus/1").json()["members"])
        i = self.post(a, "Opportunity", 0, link="https://example.test")
        self.change(b, "applied", id=i)
        self.change(c, "verify", 403, id=i)
        self.change(m, "verify", id=i)
        self.assertEqual(self.state(b)["items"][0]["checked"], 1)
        self.change(b, "report", id=i, body="Wrong dates")
        report = m.get("/state").json()["admin"]["reports"][0]
        self.assertEqual(
            m.post(
                "/do/resolve", json={"id": report["id"], "body": "Reviewed"}
            ).status_code,
            200,
        )
        self.assertIn(
            "Resolved", m.get("/state").json()["admin"]["reports"][0]["status"]
        )
        self.change(m, "hide", id=i)
        self.assertEqual(b.get("/campus/" + str(i)).status_code, 403)
        i = self.post(a, "Post", 0)
        self.change(c, "like", id=i)
        self.change(b, "comment", id=i, body="Thanks")
        self.assertEqual(
            a.get("/campus/" + str(i)).json()["comments"][0]["body"], "Thanks"
        )
        self.change(b, "settings", searches=["Books"], stats=True)
        self.assertEqual(self.state(b)["settings"]["searches"], ["Books"])

    def test_layout(self):
        layout = dict(order=["projects", "recent"], hidden=["stats"], pinned=["recent"])
        self.change(self.b, "settings", searches=["Books"], recent=True)
        self.change(self.b, "layout", **layout)
        self.assertEqual(self.state(self.b)["settings"]["searches"], ["Books"])
        self.assertNotIn("layout", self.state(self.a)["settings"])
        self.change(self.b, "settings", searches=["Books", "Labs"])
        for bad in [
            {"order": ["unknown"]}, {"order": ["stats", "stats"]},
            {"pinned": ["posts"], "hidden": ["posts"]}, {"hidden": [{}]},
        ]:
            self.change(self.b, "layout", 422, **bad)
        self.assertEqual(self.state(self.b)["settings"]["layout"], layout)
        self.change(self.b, "layout")
        self.assertEqual(self.state(self.b)["settings"]["layout"]["hidden"], [])
        self.assertEqual(self.state(self.b)["settings"]["searches"], ["Books", "Labs"])

    def test_collaborator_visibility(self):
        def eligible(client):
            return {p["id"] for p in client.get("/state").json()["collaborators"]}
        self.assertIn(2, eligible(self.b))
        self.assertNotIn(1, eligible(self.b))
        self.assertEqual(self.a.post("/do/block", json={"id": 1}).status_code, 200)
        self.assertNotIn(2, eligible(self.b))
        self.assertNotIn(1, eligible(self.a))

    def test_filtered_cursor(self):
        for index in range(14):
            self.change(self.a, "post", kind="Sale", title=f"Book {index}",
                        description="Maths", category="Books", condition="Good",
                        price=300+index, location="Library", expires="2099-01-01")
        filters = dict(query="book", category="Books", condition="Good",
                       maximum=312, minimum=300, pickup="library")
        first = self.change(self.b, "search", filters=filters)
        self.assertEqual(first["ids"], list(range(13, 1, -1)))
        second = self.change(self.b, "search", filters=filters, before=first["next"])
        self.assertEqual(second, dict(ids=[1], next=None))
        self.change(self.b, "search", 422, filters={"maximum": 1, "minimum": 2})
        self.change(self.b, "search", 422, before=-1)
        self.change(self.m, "hide", id=13)
        self.assertNotIn(13, self.change(self.b, "search", filters=filters)["ids"])
        self.a.post("/do/block", json={"id": 1})
        self.assertEqual(self.change(self.b, "search")["ids"], [])

    def test_saved_filters(self):
        data = dict(name="Books", filters=dict(kind="Sale", maximum=400))
        self.change(self.b, "filter_save", **data)
        self.change(self.b, "filter_save", 422, **data)
        saved = self.state(self.b)["filters"][0]
        self.assertFalse(self.state(self.a)["filters"])
        self.change(self.a, "filter_remove", 403, id=saved["id"])
        self.change(self.b, "layout", pinned=["recent"])
        self.assertEqual(self.state(self.b)["filters"][0], saved)
        self.change(self.b, "filter_remove", id=saved["id"])
        self.assertFalse(self.state(self.b)["filters"])

    def test_price_target(self):
        i = self.post(self.a, "Sale")
        self.change(self.a, "watch", 403, id=i, target=400)
        self.change(self.b, "watch", 422, id=i, target=500)
        self.change(self.b, "save", id=i)
        self.change(self.b, "watch", id=i, target=400)
        self.assertIsNone(self.c.get(f"/campus/{i}").json()["watch"])
        self.change(self.a, "price", id=i, price=450)
        self.assertFalse(self.b.get("/state").json()["events"])
        self.change(self.a, "price", id=i, price=400)
        self.change(self.a, "price", id=i, price=395)
        events = self.b.get("/state").json()["events"]
        self.assertEqual(sum("Target reached" in e["body"] for e in events), 1)
        self.assertIsNone(self.b.get(f"/campus/{i}").json()["watch"])

    def test_discounted_bundle(self):
        post = dict(kind="Sale", price=500, category="Books", title="Pair",
                    description="Set", expires="2099-01-01")
        for bad in ["One | 501", "A | 300\nB | 200", "A | 300\nB | -2"]:
            self.change(self.a, "post", 422, **post, bundle=bad)
        i = self.change(self.a, "post", **post, bundle="A | 350\nB | 200")["id"]
        self.change(self.a, "price", 422, id=i, price=550)
        self.change(self.b, "offer", id=i, price=500, note="Both books")
        self.change(self.a, "accept", id=i, deal=1)
        self.assertEqual(self.state(self.b)["items"][0]["state"], "Reserved")

    def test_flash_expiry(self):
        i = self.post(self.a, "Sale")
        self.change(self.b, "flash", 403, id=i, price=400, minutes=15)
        self.change(self.a, "flash", 422, id=i, price=500, minutes=15)
        self.change(self.a, "flash", id=i, price=400, minutes=15)
        self.change(self.a, "price", 422, id=i, price=300)
        item = self.state(self.b)["items"][0]
        self.assertEqual((item["regular"], item["price"]), (500,400))
        self.change(self.b, "offer", id=i, price=400, quote=400, note="On sale")
        with patch("time.time", return_value=item["flash_end"]):
            self.change(self.c, "offer", 409, id=i, price=400, quote=400, note="Stale")
            self.assertEqual(self.state(self.c)["items"][0]["price"], 500)
            self.assertEqual(self.state(self.b)["deals"][0]["price"], 400)
            self.assertEqual(len(self.b.get(f"/campus/{i}").json()["prices"]), 3)
