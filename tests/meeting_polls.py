"""Run from repository root with python -m unittest discover -s tests -p meeting_polls.py."""
import asyncio
import os
import tempfile
import unittest
from unittest.mock import patch

import httpx


def seed(server):
    with server.db() as q:
        for u, name in enumerate(["Asha", "Ishan", "Mira", "Adi"], 1):
            q("INSERT INTO users(id,email,name) VALUES(?,?,?)",(u,name+"@example.test",name))
            q("INSERT INTO sessions VALUES(?,?,?)",(server.digest(str(u)),u,server.now()+3600))
        terms = '{"title":"Design team","budget":"100","deadline":"2030-01-01","currency":"INR"}'
        q("INSERT INTO projects(id,owner,state,terms) VALUES(1,1,'Active',?)",(terms,))
        q("INSERT INTO rooms(id,p,c) VALUES(1,1,2)")
        q("INSERT INTO versions(id,r,author,terms) VALUES(1,1,1,?)",(terms,))
        q("INSERT INTO spaces VALUES(1,1,1)")
        q("INSERT INTO team VALUES(1,3)")


class Meetings(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, DATABASE=tmp.name+"/test.db")
        env.start()
        self.addCleanup(env.stop)
        import server
        server.migrate()
        seed(server)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app),
                                        base_url="http://localhost")
        self.addAsyncCleanup(self.client.aclose)
        self.slots = [server.now()+3600, server.now()+7200]
        self.poll = dict(subject="Sprint", minutes=30, slots=self.slots)
        self.vote = dict(id=1, answers=["maybe","yes"])
        self.book = dict(id=1, revision=1, members=[1,2,3], starts=self.slots[1])

    async def call(self, u, action="", code=200, **data):
        options = dict(headers={"X-Pact":"1","Cookie":f"pact={u}"})
        if action:
            res = await self.client.post("/team/1/"+action,json=data,**options)
        else:
            res = await self.client.get("/team/1",**options)
        self.assertEqual(res.status_code,code,res.text)
        return res.json()

    async def test_booking_race(self):
        await self.call(1,"poll",**self.poll)
        await self.call(2,"vote",**self.vote)
        await self.call(2,"bookPoll",403,**self.book)
        await self.call(1,"bookPoll",409,**dict(self.book,revision=0))
        async def book():
            return await self.client.post("/team/1/bookPoll",json=self.book,
                headers={"Cookie":"pact=1","X-Pact":"1"})
        results = await asyncio.gather(book(),book())
        self.assertEqual(sorted(r.status_code for r in results),[200,409])
        team = await self.call(2)
        self.assertEqual(team["polls"],[])
        self.assertEqual(len(team["meetings"]),1)
        self.assertEqual(team["meetings"][0]["starts"],self.slots[1])

    async def test_access_and_removal(self):
        await self.call(4,"poll",403,**self.poll)
        await self.call(1,"poll",**self.poll)
        await self.call(3,"vote",**self.vote)
        await self.call(1,"remove",id=3)
        await self.call(3,code=403)
        self.assertEqual((await self.call(1))["polls"][0]["votes"],{})
        await self.call(1,"bookPoll",409,**self.book)
        await self.call(1,"closePoll",id=1,revision=1,members=[1,2])

    async def test_validation_edits_and_calendar(self):
        await self.call(1,"poll",422,**dict(self.poll,slots=[self.slots[0]]*2))
        await self.call(1,"poll",**self.poll)
        await self.call(2,"vote",422,id=1,answers=["yes"])
        await self.call(2,"vote",**self.vote)
        await self.call(2,"vote",409,**self.vote)
        await self.call(2,"vote",id=1,answers=["yes","yes"],previous=self.vote["answers"])
        await self.call(1,"schedule",subject="Review",starts=self.slots[1]-60,minutes=15)
        self.assertEqual((await self.call(2))["polls"][0]["busy"],[self.slots[1]])
        await self.call(1,"bookPoll",409,**dict(self.book,revision=2))
