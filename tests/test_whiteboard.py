import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from meeting_polls import seed


class Board(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, DATABASE=tmp.name+"/board.db")
        env.start()
        self.addCleanup(env.stop)
        import server
        self.server = server
        server.migrate()
        server.limits.clear()
        seed(server)
        self.note = dict(op="add",kind="note",color="mint",x=35,y=50,text="Ship")
        self.ink = dict(op="add",kind="ink",color="blue",points=[[0,1],[20,45]])
        self.client = TestClient(server.app, headers={"X-Pact":"1"})

    def call(self, u, data=None, code=200, since=0):
        self.client.cookies.set("pact",str(u))
        r = (self.client.post("/board/1",json=data) if data is not None else
             self.client.get("/board/1",params=dict(since=since)))
        self.assertEqual(r.status_code,code,r.text)
        return r.json()

    def test_versions_and_delete(self):
        self.call(3,self.note)
        self.call(1,self.ink)
        self.assertEqual(len(self.call(2)["changes"]),2)
        move = dict(op="move",id=1,x=100,y=125,version=1)
        self.call(2,move)
        self.call(1,move,409)
        delta = self.call(1,since=2)
        self.assertEqual([o["x"] for o in delta["changes"]],[100])
        remove = dict(op="remove",id=1,version=3)
        self.call(2,remove,403)
        self.call(1,remove)
        self.assertEqual(self.call(3,since=3)["ids"],[2])
        self.assertNotIn("changes",self.call(1,since=4))
        self.assertNotIn("board",self.client.get("/team/1").json())

    def test_permissions_and_bounds(self):
        self.call(4,code=403)
        self.call(4,self.note,403)
        for item in [dict(self.note,x=True),dict(self.note,text="x"*81),
                     dict(self.ink,points=[[0,1]]*257),dict(self.ink,points=[[0,0],[1025,1]])]:
            self.call(1,item,422)
        self.assertEqual(self.call(1)["version"],0)
        with self.server.db() as q:
            q("DELETE FROM team WHERE u=3")
            q("UPDATE projects SET state='Disputed'")
        self.call(3,code=403)
        self.call(1,self.ink,403)
        self.assertFalse(self.call(1)["writable"])
