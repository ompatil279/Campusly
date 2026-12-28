"""Optional meeting for reserved orders. Only the buyer sees the code."""
from datetime import datetime
import secrets


def update(q,u,j,d,action,now,text,allow,valid,amount,other):
    if action=="meet":
        when=text(d,"meeting",16)
        try:
            moment=datetime.strptime(when,"%Y-%m-%dT%H:%M")
        except ValueError:
            valid(False,"Choose a meeting time")
        valid(moment>datetime.now(),"Select a future time in campus time")
        q("""INSERT INTO pickups VALUES(?,?,?,?,1,'Proposed',NULL,NULL)
             ON CONFLICT(d) DO UPDATE SET proposed=excluded.proposed,place=excluded.place,
             meeting=excluded.meeting,version=version+1,status='Proposed',code=NULL,expires=NULL""",
          (j,u,text(d,"place",120),when))
        return
    p=q("SELECT * FROM pickups WHERE d=?",(j,)).fetchone()
    allow(p and p["version"]==amount(d.get("version")))
    if action=="agree":
        allow(p["proposed"]!=u and p["status"]=="Proposed")
        q("UPDATE pickups SET status='Agreed' WHERE d=?",(j,))
    elif action=="issue_code":
        allow(p["status"]=="Agreed")
        code=f"{secrets.randbelow(100000000):08d}"
        q("UPDATE pickups SET code=?,expires=? WHERE d=?",(code,now()+600,j))
    else:
        allow(p["status"]!="Failed")
        q("UPDATE pickups SET status='Failed',code=NULL,expires=NULL WHERE d=?",(j,))
        q("INSERT INTO reports(u,target,body,status) VALUES(?,?,?,'Open')",
          (u,other,f"Pickup #{j} · "+text(d,"reason",500)))


def verify(q,j,d,mine,now,allow,valid):
    p=q("SELECT * FROM pickups WHERE d=?",(j,)).fetchone()
    if not p:
        return
    allow(p["status"]=="Agreed")
    if mine:
        valid(p["code"] and p["expires"]>now() and p["code"]==d.get("code"),
              "Ask for a current handover code")
        q("UPDATE pickups SET code=NULL,expires=NULL WHERE d=?",(j,))
