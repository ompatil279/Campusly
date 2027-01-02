"""Compare full and incremental board reads of the same synthetic board."""
import os
from pathlib import Path
import sys
import tempfile
from fastapi.testclient import TestClient
from meeting_polls import seed


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE"] = tmp+"/sample.db"
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        import server
        import whiteboard
        seed(server)
        with server.db() as q:
            for n in range(50):
                obj = dict(op="add",kind="note",color="mint",text=f"Planning note {n}",
                           x=(n*75)%800,y=(n*64)%470)
                whiteboard.write(q,1,2,1,obj)
            whiteboard.write(q,1,2,1,dict(op="move",id=1,version=1,x=55,y=99))
        with TestClient(server.app,cookies={"pact":"1"}) as client:
            full,delta,unchanged = [client.get(f"/board/1?since={v}").raise_for_status()
                                     for v in (0,50,51)]
            assert len(full.json()["changes"]) == 50
            assert delta.json()["changes"] == [full.json()["changes"][-1]]
            assert "changes" not in unchanged.json()
            print("Response body bytes, full / one move / unchanged",
                  len(full.content),len(delta.content),len(unchanged.content))
