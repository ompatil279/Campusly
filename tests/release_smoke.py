"""Run against an operator-selected trusted previous checkout and synthetic data only."""
from contextlib import contextmanager
from pathlib import Path
import os
import secrets
import subprocess
import sys
import tempfile
import time

import httpx

URL="http://127.0.0.1:8347"
ROOT=Path(__file__).resolve().parents[1]


@contextmanager
def running(root,file):
    env={**os.environ,"DATABASE":str(file),"ORIGIN":URL,"AI_KEY":"","SMTP_HOST":""}
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","server:app","--port","8347",
                           "--log-level","warning"],cwd=root,env=env)
    try:
        with httpx.Client(base_url=URL,headers={"X-Pact":"1"},trust_env=False) as client:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError("Startup failed")
                try:
                    client.get("/options").raise_for_status()
                    break
                except httpx.ConnectError:
                    time.sleep(.1)
            else:
                raise TimeoutError("Local service unavailable")
            assert client.get("/").is_success
            yield client
    finally:
        proc.terminate()
        proc.wait(timeout=12)


def manage(db,*args):
    subprocess.run([sys.executable,"manage.py",*args],cwd=ROOT,check=True,
                   env={**os.environ,"DATABASE":str(db)})


def verify(client,credentials):
    client.post("/auth/login",json=credentials).raise_for_status()
    assert client.get("/state").raise_for_status().json()["campus"]["items"][0]["title"]=="Sample book"


if __name__=="__main__":
    previous=Path(sys.argv[1]).resolve(strict=True)
    assert previous!=ROOT and (previous/"server.py").is_file()
    credentials=dict(email="sample@example.test",password=secrets.token_hex(16))
    with tempfile.TemporaryDirectory() as tmp:
        source,backup,rollback=[Path(tmp)/x for x in ("previous.db","snapshot.db","rollback.db")]
        with running(previous,source) as client:
            client.post("/auth/register",json=dict(name="Sample",**credentials)).raise_for_status()
            client.post("/campus/post",json=dict(kind="Sale",title="Sample book",description="Sample",
                        condition="New",category="Books",price=100,expires="2099-01-01")).raise_for_status()
        manage(source,"backup",backup)
        for _ in range(2):
            with running(ROOT,source) as client:
                verify(client,credentials)
                assert client.get("/insights").raise_for_status().json()["products"][0]["title"]=="Sample book"
        manage(source,"check")
        manage(backup,"restore",rollback)
        manage(rollback,"check")
        with running(previous,rollback) as client:
            verify(client,credentials)
        print("Previous release, upgrade, restart and rollback passed")
