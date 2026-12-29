import unittest, os, tempfile
from fastapi.testclient import TestClient
from unittest.mock import patch


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, DATABASE=tmp.name + "/test.db")
        env.start()
        self.addCleanup(env.stop)
        import server

        self.s = server
        server.limits.clear()
        server.migrate()
        self.a, self.b, self.c = [
            TestClient(server.app, headers={"X-Pact": "1"}) for _ in range(3)
        ]
        for i, x in enumerate([self.a, self.b, self.c]):
            self.assertEqual(
                x.post(
                    "/auth/register",
                    json=dict(
                        name="User " + str(i),
                        email=str(i) + "@example.test",
                        password="testing password",
                    ),
                ).status_code,
                200,
            )
        self.t = dict(
            title="Map",
            description="Campus routes",
            category="Web",
            deliverables="App",
            scope="Navigation",
            deadline="2099-01-01",
            budget="5000",
            currency="INR",
            milestones="Delivery",
            ip="Shared",
            revisions="2",
            cancellation="Mutual",
        )

    def post(self, x, n, expected=200, **data):
        r = x.post("/do/" + n, json=data)
        self.assertEqual(r.status_code, expected, (n, r.text))
        return r.json()

    def test_boundaries(self):
        a, b, c = self.a, self.b, self.c
        self.assertEqual(
            a.post(
                "/do/profile", headers={"origin": "https://wrong.example"}, json={}
            ).status_code,
            403,
        )
        self.post(b, "suspend", 403, id=1)
        p = self.post(a, "draft", terms=self.t)["p"]
        self.assertFalse(b.get("/state").json()["projects"])
        self.post(a, "publish", p=p, terms=self.t, invite=2)
        self.post(c, "discuss", 403, p=p)
        self.post(a, "block", id=2)
        self.post(b, "discuss", 403, p=p)
        self.assertEqual(c.get("/refs/1").status_code, 403)
        self.assertEqual(b.post("/auth/logout", json={}).status_code, 200)
        self.assertEqual(b.get("/state").status_code, 401)

    def test_offer_deadline_and_notes(self):
        a,b,c = self.a,self.b,self.c
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        self.post(b,"offer",422,r=r,terms=self.t,hours=721)
        self.post(b,"offer",r=r,terms=self.t,hours=1)
        self.post(a,"private_note",r=r,body="Private ceiling")
        self.post(c,"private_note",403,r=r,body="No")
        path = f"/room/{r}"
        self.assertEqual(a.get(path).json()["note"],"Private ceiling")
        self.assertNotIn("Private ceiling",b.get(path).text)
        self.assertNotIn("Private ceiling",b.get("/state").text)
        self.post(a,"private_note",r=r,body="")
        self.assertEqual(a.get(path).json()["note"],"")
        v = b.get(path).json()["versions"][0]
        self.post(b,"approve",r=r,v=v["id"])
        with patch.object(self.s,"now",return_value=v["expires"]):
            self.post(a,"approve",409,r=r,v=v["id"])
            self.s.settle_due()
            self.assertEqual(a.get(path).json()["versions"][0]["status"],"Expired")
            self.post(a,"offer",r=r,v=v["id"],terms=self.t)
            self.assertEqual(b.get(path).json()["versions"][1]["status"],"Pending")

    def test_simultaneous_assignment(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        p = self.post(self.a, "publish", terms=self.t)["p"]
        pending = []
        for client in (self.b, self.c):
            r = self.post(client, "discuss", p=p)["r"]
            self.post(client, "offer", r=r, terms=self.t)
            v = client.get(f"/room/{r}").json()["versions"][0]["id"]
            self.post(self.a, "approve", r=r, v=v)
            pending.append((client,r,v))
        barrier = Barrier(2, timeout=5)
        def approve(triple):
            client,r,v = triple
            barrier.wait()
            return client.post("/do/approve", json={"r":r,"v":v}).status_code
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(approve, pending))
        self.assertEqual(sorted(results), [200,403])
        _, winner, selected = pending[results.index(200)]
        with self.s.db() as q:
            self.assertEqual(q("SELECT r,v FROM spaces").fetchall(),[dict(r=winner,v=selected)])
            self.assertEqual(sorted(v["status"] for v in q("SELECT status FROM versions")),
                             ["Agreed","Closed"])
            self.assertEqual(len(q("SELECT u FROM approvals WHERE v=?", (selected,)).fetchall()),2)

    def test_shared_studio(self):
        a,b,c = self.a,self.b,self.c
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        self.post(b,"offer",r=r,terms=self.t)
        for user in (b,a):
            self.post(user,"approve",r=r,v=1)
        path = f"/team/{r}"
        self.assertEqual(a.post(path+"/add",json={"id":3}).status_code,200)
        note = {"version":0,"body":"Team plan"}
        self.assertEqual(c.post(path+"/notes",json=note).status_code,200)
        self.assertEqual(a.post(path+"/notes",json=note).status_code,409)
        meeting = dict(subject="Review",starts=self.s.now()+3600,minutes=30)
        self.assertEqual(b.post(path+"/schedule",json=meeting).status_code,200)
        self.assertEqual(c.post(path+"/schedule",json=meeting).status_code,409)
        view = c.get(path).json()
        self.assertEqual(view["note"]["body"],"Team plan")
        self.assertFalse(set(view) & {"tasks","approvals","files","versions","payments"})
        self.assertEqual(c.get(f"/room/{r}").status_code,403)
        self.assertEqual(c.post(path+"/unschedule",json={"id":1}).status_code,403)
        self.assertEqual(a.post(path+"/unschedule",json={"id":1}).status_code,200)
        self.assertEqual(a.post(path+"/remove",json={"id":3}).status_code,200)
        self.assertEqual(c.post(path+"/notes",json=note).status_code,403)

    def test_studio_tasks(self):
        a,b = self.a,self.b
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        self.post(b,"offer",r=r,terms=self.t)
        for user in (b,a):
            self.post(user,"approve",r=r,v=1)
        first = self.post(a,"task",r=r,body="Plan",priority="High")["task"]
        second = self.post(a,"task",r=r,body="Build",prerequisite=first,
                           milestone="Yes",due="2099-01-01")["task"]
        sub = self.post(b,"task",r=r,body="Test",parent=second)["task"]
        self.post(a,"task",422,r=r,body="Phantom",parent=999)
        self.post(a,"task",422,r=r,body="Loop",parent=second,prerequisite=second)
        self.post(b,"move",409,r=r,id=sub,status="Doing")
        self.post(a,"move",r=r,id=first,status="Done")
        self.post(b,"move",409,r=r,id=second,status="Done")
        self.post(b,"move",r=r,id=sub,status="Done")
        self.post(a,"move",409,r=r,id=first,status="Doing")
        self.post(a,"move",r=r,id=second,status="Done")
        self.post(b,"move",409,r=r,id=sub,status="Doing")
        self.post(self.c,"move",403,r=r,id=second,status="To do")
        tasks = a.get(f"/room/{r}").json()["tasks"]
        self.assertEqual(tasks[0]["priority"],"High")
        self.assertEqual(tasks[1]["milestone"],1)
        self.assertTrue(all(t["status"]=="Done" for t in tasks))

    def test_message_retries_and_pages(self):
        a,b,c = self.a,self.b,self.c
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        data = dict(r=r,body="First",nonce="test_retry_12345")
        ack = self.post(b,"message",**data)
        self.assertEqual(ack,self.post(b,"message",**data))
        self.post(b,"message",409,**dict(data,body="Changed"))
        self.post(a,"read",403,r=r,id=999)
        with self.s.db() as q:
            self.assertEqual(q("SELECT count(*) n FROM messages").fetchone()["n"],1)
            for n in range(55):
                q("INSERT INTO messages(r,u,body,created) VALUES(?,?,?,?)",(r,2,str(n),1))
        first = a.get(f"/room/{r}").json()
        self.assertTrue(first["more"])
        self.assertEqual(len(first["messages"]),50)
        cursor = first["messages"][0]["id"]
        self.post(b,"message",r=r,body="New")
        path = f"/room/{r}?before={cursor}"
        older = a.get(path).json()
        self.assertEqual([m["id"] for m in older["messages"]+first["messages"]],list(range(1,57)))
        self.assertFalse(older["more"])
        self.assertEqual(c.get(path).status_code,403)

    def test_inbox_controls(self):
        a,b = self.a,self.b
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        self.assertTrue(a.get("/state").json()["rooms"][0]["request"])
        self.post(a,"allow_chat",r=r)
        self.post(a,"folder",r=r,folder="Lab")
        self.post(a,"mute",r=r)
        self.post(a,"quiet",hide=True)
        m = self.post(b,"message",r=r,body="Hello")["message"]
        self.post(a,"star",r=r,id=m)
        self.assertEqual(len(a.get(f"/room/{r}").json()["highlights"]),1)
        self.assertFalse(b.get(f"/room/{r}").json()["highlights"])
        mine = a.get("/state").json()
        self.assertFalse(mine["rooms"][0]["request"])
        self.assertFalse(any("New message" in e["body"] for e in mine["events"]))
        self.assertEqual(mine["rooms"][0]["folder"],"Lab")
        peer = b.get("/state").json()
        self.assertFalse(peer["rooms"][0]["folder"])
        self.assertIsNone(next(x for x in peer["people"] if x["id"]==1)["seen"])
        self.post(b,"delete",r=r,id=m)
        self.assertFalse(a.get(f"/room/{r}").json()["highlights"])

    def test_passport_visibility(self):
        a,b = self.a,self.b
        self.post(a,"profile",name="Test",profile=dict(college="Hidden College",skills="Python",achievements="First Sale"))
        path = "/passport/1"
        self.assertNotIn("badges",b.get(path).json())
        self.assertEqual(a.post("/passport/settings",json=dict(hidden=["Education"],layout="Skills")).status_code,200)
        self.assertNotIn("Hidden College",b.get("/state").text)
        self.assertNotIn("Hidden College",b.get(path).text)
        self.assertFalse(b.get(path).json()["badges"])
        self.assertNotIn("visits",b.get(path).json())
        self.assertGreater(a.get(path).json()["visits"],0)
        self.assertEqual(b.get(path+"?format=export").status_code,403)
        self.assertIn("Hidden College",a.get(path+"?format=export").text)
        self.assertTrue(b.get(path+"?format=pdf").content.startswith(b"%PDF"))
        self.assertEqual(b.get(path+"?format=qr").headers["content-type"],"image/png")
        self.post(a,"block",id=2)
        self.assertEqual(b.get(path).status_code,403)
        self.assertNotIn("Python",b.get("/state").text)

    def create_role(self):
        a,b,c = self.a,self.b,self.c
        p = self.post(a,"publish",terms=self.t)["p"]
        r = self.post(b,"discuss",p=p)["r"]
        self.post(b,"offer",r=r,terms=self.t)
        for x in (a,b):
            self.post(x,"approve",r=r,v=1)
        data = dict(r=r,title="Designer",skills="UX",activity="Research",hours="Weekends",seats=1)
        self.assertEqual(b.post("/roles/create",json=data).status_code,403)
        role = a.post("/roles/create",json=data).json()["role"]
        return role, r

    def test_role_close_sync(self):
        role, _ = self.create_role()
        payload = dict(role=role, pitch="Available")
        self.assertEqual(self.c.post("/roles/apply", json=payload).status_code, 200)
        observed = []

        class Listener:
            async def send_text(socket, message):
                with self.s.db() as q:
                    row = q("SELECT status FROM applicants WHERE role=?", (role,)).fetchone()
                    observed.append((message, row["status"]))

        with patch.dict(self.s.clients, {Listener(): 2, Listener(): 3}):
            self.assertEqual(self.c.post("/roles/close", json=payload).status_code, 403)
            self.assertFalse(observed)
            self.assertEqual(self.a.post("/roles/close", json=payload).json(), {"role": role})
            self.assertEqual(self.a.post("/roles/close", json=payload).status_code, 200)
            self.assertEqual(observed, [("sync", "Closed")] * 2)
        self.assertEqual(self.b.get("/state").json()["roles"], [])
        self.assertEqual(self.c.get("/state").json()["roles"][0]["mine"], "Closed")
        self.assertEqual(self.c.post("/roles/apply", json=payload).status_code, 403)

    def test_role_membership(self):
        a,b,c = self.a,self.b,self.c
        role, r = self.create_role()
        payload = dict(role=role,pitch="My application")
        self.assertEqual(c.post("/roles/apply",json=payload).status_code,200)
        self.assertNotIn("My application",b.get("/state").text)
        self.assertEqual(c.post("/roles/accept",json=payload).status_code,403)
        self.assertEqual(c.get(f"/team/{r}").status_code,403)
        self.assertEqual(a.post("/roles/accept",json=dict(role=role,candidate=3)).status_code,200)
        self.assertEqual(c.get(f"/team/{r}").status_code,200)
        self.assertEqual(c.get(f"/room/{r}").status_code,403)
        self.assertEqual(c.get("/state").json()["roles"][0]["filled"],1)
        a.post(f"/team/{r}/remove",json=dict(id=3))
        self.assertEqual(c.get("/state").json()["roles"][0]["filled"],0)
        self.assertEqual(a.post("/roles/invite",json=dict(payload,candidate=3)).status_code,200)
        self.assertEqual(c.post("/roles/accept",json=payload).status_code,200)

    def test_negotiation(self):
        a, b, c = self.a, self.b, self.c
        p = self.post(a, "publish", terms=self.t)["p"]
        r = self.post(b, "discuss", p=p)["r"]
        self.post(c, "discuss", p=p)
        self.post(b, "message", r=r, body="hello")
        self.assertEqual(a.get("/state").json()["rooms"][-1]["unread"], 1)
        self.assertEqual(c.get("/room/1").status_code, 403)
        self.assertEqual(
            b.post(
                "/file/room/1", files={"file": ("sample.txt", b"private")}
            ).status_code,
            200,
        )
        self.assertEqual(a.get("/download/1").content, b"private")
        self.assertEqual(c.get("/download/1").status_code, 403)
        self.post(b, "offer", r=r, terms=self.t)
        self.post(a, "approve", r=r, v=1)
        self.post(a, "approve", 409, r=r, v=1)
        self.post(b, "offer", r=r, v=1, terms={**self.t, "budget": "5500"})
        self.post(a, "approve", 409, r=r, v=1)
        self.post(b, "approve", r=r, v=2)
        self.post(b, "task", 403, r=r, body="early")
        self.post(a, "approve", r=r, v=2)
        self.assertEqual(c.get("/state").json()["rooms"][0]["status"], "Closed")
        self.assertEqual(c.get("/pdf/agreement/2").status_code, 403)
        self.assertTrue(a.get("/pdf/agreement/2").content.startswith(b"%PDF"))
        self.assertEqual(c.get("/team/1").status_code, 403)
        self.assertEqual(b.post("/team/1/add", json={"id": 3}).status_code, 403)
        self.assertEqual(a.post("/team/1/add", json={"id": 3}).status_code, 200)
        self.assertEqual(
            c.post("/team/1/send", json={"body": "group only"}).status_code, 200
        )
        self.assertEqual(a.get("/team/1").json()["messages"][0]["body"], "group only")
        msg = dict(body="Again",nonce="team_retry_1234")
        ack = c.post("/team/1/send",json=msg).json()
        self.assertEqual(c.post("/team/1/send",json=msg).json(),ack)
        self.assertEqual(a.get("/state").json()["groups"][0]["unread"],2)
        self.assertEqual(a.post("/team/1/read",json=dict(last=ack["message"])).status_code,200)
        self.assertEqual(a.get("/state").json()["groups"][0]["unread"],0)
        self.assertEqual(c.get("/room/1").status_code, 403)
        self.assertEqual(c.get("/download/1").status_code, 403)
        self.assertEqual(a.post("/team/1/remove", json={"id": 3}).status_code, 200)
        self.assertEqual(c.get("/team/1").status_code, 403)
        self.post(a, "task", r=r, body="Design")
        self.post(b, "move", r=r, id=1, status="Done")
        self.post(b, "request", 422, r=r, amount=5501, label="Too high")
        self.post(b, "request", r=r, amount=5000, label="Design")
        self.post(b, "pay", 403, r=r, id=1)
        self.post(a, "pay", r=r, id=1)
        self.post(a, "pay", 403, r=r, id=1)
        self.assertTrue(b.get("/pdf/invoice/1").content.startswith(b"%PDF"))
        self.post(a, "refund", r=r, id=1)
        self.post(b, "return", r=r, id=1)
        self.post(b, "submit", r=r, body="v1")
        self.post(a, "revise", r=r, body="More detail")
        self.post(b, "submit", r=r, body="v2")
        self.post(a, "complete", r=r)
        self.post(b, "review", r=r, scores=[5] * 7, body="Good")
        self.post(a, "close", r=r)
        work=b.get("/insights").json()["work"][0]
        self.assertTrue(work["finished"]>=work["agreed"])
        self.assertFalse(c.get("/insights").json()["work"])
        self.assertEqual(b.get("/state").json()["projects"][0]["state"], "Closed")

    def test_terms(self):
        from fastapi import HTTPException

        for value in ["0", "-1", "1.1", "NaN", "100000001"]:
            with self.assertRaises(HTTPException):
                self.s.terms({**self.t, "budget": value})

    def test_dispute(self):
        a, b, c = self.a, self.b, self.c
        with self.s.db() as q:
            q("UPDATE users SET admin=1 WHERE id=3")
        self.assertEqual(c.get("/state").json()["admin"]["count"], 0)
        self.post(c, "commission", id=5)
        p = self.post(a, "publish", terms=self.t)["p"]
        r = self.post(b, "discuss", p=p)["r"]
        self.post(b, "offer", r=r, terms=self.t)
        self.post(a, "approve", r=r, v=1)
        self.post(b, "approve", r=r, v=1)
        self.post(a, "dispute", r=r, body="Delivery")
        self.post(b, "request", 403, r=r, amount=100, label="Blocked")
        self.post(c, "resolve", id=1, body="Resume")
        self.post(b, "request", r=r, amount=100, label="Allowed")
        self.assertEqual(a.get("/state").json()["payments"][0]["fee"], 5)
        self.post(c, "suspend", id=2)
        self.assertEqual(b.get("/state").status_code, 401)

    def test_copilot_consent(self):
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.new("RGB",(10,10)).save(buf,"PNG")
        files = {"file":("sample.png",buf.getvalue())}
        with patch("assistant_api.suggest",return_value={"text":"Draft"}) as provider:
            self.assertEqual(self.a.post("/suggest",json=dict(context="Private")).status_code,403)
            self.assertEqual(self.a.post("/file/copilot/draft/photo",files=files).status_code,403)
            provider.assert_not_called()
            self.assertEqual(self.a.post("/suggest",json=dict(context="Allowed",consent=True)).status_code,200)
            provider.assert_called_once_with("Allowed")
            self.assertEqual(self.a.post("/file/copilot/draft/photo",headers={"X-Photo-Consent":"yes"},files=files).status_code,200)
            self.assertTrue(provider.call_args.args[1].startswith(bytes.fromhex("ffd8")))
            self.assertFalse(self.a.get("/state").json()["campus"]["items"])

    def test_unconfigured_providers(self):
        with patch.dict(os.environ, GOOGLE_CLIENT_ID="", AI_KEY="", SMTP_HOST=""):
            self.assertEqual(
                self.a.get("/google", follow_redirects=False).status_code, 503
            )
            self.assertEqual(
                self.a.post("/suggest", json={"context":"Plan","consent":True}).status_code, 503
            )
            self.assertEqual(
                self.a.post(
                    "/auth/recover", json={"email": "0@example.test"}
                ).status_code,
                503,
            )

    def test_stripe_sandbox(self):
        import json, hmac, hashlib, time

        a, b = self.a, self.b
        p = self.post(a, "publish", terms=self.t)["p"]
        r = self.post(b, "discuss", p=p)["r"]
        self.post(b, "offer", r=r, terms={**self.t, "currency": "EUR"})
        self.post(a, "approve", r=r, v=1)
        self.post(b, "approve", r=r, v=1)
        self.post(b, "request", r=r, amount=50, label="Design")
        with patch.dict(
            os.environ,
            STRIPE_TEST_KEY="sk_test_fixture",
            STRIPE_WEBHOOK_SECRET="whsec_fixture",
        ), patch(
            "sandbox.create",
            return_value=("session", "https://checkout.stripe.com/test"),
        ):
            self.assertEqual(a.post("/checkout/1", json={}).status_code, 200)
            self.assertEqual(b.post("/checkout/1", json={}).status_code, 403)
            self.post(a, "pay", 403, r=r, id=1)
            event = {
                "id": "evt1",
                "type": "checkout.session.completed",
                "livemode": False,
                "data": {
                    "object": {
                        "id": "session",
                        "amount_total": 5000,
                        "currency": "eur",
                        "payment_status": "paid",
                    }
                },
            }
            raw = json.dumps(event).encode()
            stamp = str(int(time.time()))
            signature = hmac.new(
                b"whsec_fixture", stamp.encode() + b"." + raw, hashlib.sha256
            ).hexdigest()
            headers = {"stripe-signature": "t=" + stamp + ",v1=" + signature}
            self.assertEqual(
                a.post(
                    "/stripe/webhook", content=raw + b" ", headers=headers
                ).status_code,
                400,
            )
            for i in range(2):
                self.assertEqual(
                    a.post("/stripe/webhook", content=raw, headers=headers).status_code,
                    200,
                )
            row = a.get("/state").json()["payments"][0]
            self.assertEqual((row["state"], row["currency"]), ("Paid", "EUR"))

    def test_public_preview(self):
        a, b = self.a, self.b
        public = TestClient(self.s.app)
        def feed():
            return public.get("/options").json()["showcase"]
        private = self.post(a, "publish", terms=self.t, invite=2)["p"]
        self.post(a, "preview", 403, kind="project", public=True, id=private, title="Map")
        p = self.post(a, "publish", terms=self.t)["p"]
        self.assertFalse(any(feed().values()))
        opts = dict(kind="project", public=True, id=p, title="Map")
        self.post(b, "preview", 403, **opts)
        self.post(a, "preview", **opts)
        self.assertEqual(feed()["Project"], ["Map"])
        self.post(a, "publish", p=p, terms={**self.t, "title": "Other"})
        self.assertEqual(feed()["Project"], [])
        self.post(a, "preview", 409, **opts)
        post = a.post("/campus/post", json=dict(
            kind="Sale", title="Notebook", description="Private detail",
            category="Books", price="300", expires="2099-08-01"
        )).json()
        opts = dict(kind="listing", public=True, id=post["id"], title="Notebook")
        self.assertEqual(feed()["Sale"], [])
        self.post(b, "preview", 403, **opts)
        self.post(a, "preview", **opts)
        self.assertEqual(feed()["Sale"], ["Notebook"])
        self.assertNotIn("Private detail", str(feed()))
        self.post(a, "preview", **{**opts, "public": False})
        self.assertEqual(feed()["Sale"], [])
        self.post(a, "preview", **opts)
        self.assertEqual(a.post("/campus/close",json={"id":post["id"]}).status_code, 200)
        self.assertEqual(feed()["Sale"], [])
