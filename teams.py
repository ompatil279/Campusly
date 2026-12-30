"""A role advert is public to members. Only acceptance grants Studio access."""
import json

from fastapi import Request

ACTIVITIES = ("Hackathon","Startup","Research","College club","Competition","Open source","Independent")


def openings(q, u):
    rows = q("""SELECT o.id,o.owner,o.title,o.activity,o.skills,o.hours,o.seats,o.closed,
                  CASE WHEN o.owner=? THEN (
                      SELECT json_group_array(json_object('u',ap.u,'status',ap.status,'pitch',ap.pitch))
                      FROM applicants ap JOIN users person ON person.id=ap.u
                      WHERE ap.role=o.id AND NOT person.suspended AND NOT EXISTS(
                          SELECT 1 FROM blocks WHERE (u=o.owner AND b=ap.u) OR (b=o.owner AND u=ap.u))
                  ) END applicant_json,
                  (SELECT count(*) FROM applicants WHERE role=o.id AND status='Accepted') filled,
                  (SELECT status FROM applicants WHERE role=o.id AND u=?) mine,
                  CASE WHEN o.owner=? OR EXISTS(SELECT 1 FROM team WHERE r=o.r AND u=?)
                       OR rm.c=? THEN o.r END workspace
                FROM openings o JOIN spaces s ON s.r=o.r JOIN projects p ON s.p=p.id
                JOIN rooms rm ON rm.id=o.r JOIN users a ON a.id=o.owner
                WHERE p.state IN ('In progress','Revision requested') AND NOT a.suspended
                AND NOT EXISTS(SELECT 1 FROM blocks WHERE (u=? AND b=o.owner) OR (b=? AND u=o.owner))
                AND (NOT o.closed OR o.owner=? OR EXISTS(SELECT 1 FROM applicants WHERE role=o.id AND u=?))
                ORDER BY o.id DESC""",(u,)*9).fetchall()
    for row in rows:
        applicants = row.pop("applicant_json")
        if applicants is not None:
            row["applicants"] = json.loads(applicants)
    return rows


def install(app,db,user,field,check,number,blocked,notify,signal,throttle,group,clients):
    @app.post("/roles/{action}")
    async def update(action:str, req:Request, d:dict):
        with db() as q:
            u = user(q,req)["id"]
            throttle("roles"+str(u),60)
            ids = {u}
            if action == "create":
                r = number(d.get("r"))
                workspace,_ = group(q,u,r)
                check(workspace["owner"]==u and workspace["state"] in ("In progress","Revision requested"))
                check(d.get("activity") in ACTIVITIES)
                role = q("""INSERT INTO openings(r,owner,title,activity,skills,hours,seats)
                           VALUES(?,?,?,?,?,?,?)""",(r,u,field(d,"title",90),d["activity"],
                           field(d,"skills",300),field(d,"hours",140),number(d.get("seats"),30))).lastrowid
            else:
                role = number(d.get("role"))
                o = q("""SELECT o.*,rm.c FROM openings o JOIN spaces s ON s.r=o.r
                         JOIN rooms rm ON rm.id=o.r JOIN projects p ON p.id=s.p
                         JOIN users a ON o.owner=a.id WHERE o.id=? AND NOT a.suspended
                         AND p.state IN ('In progress','Revision requested')""",(role,)).fetchone()
                check(o)
                r, owner = o["r"], o["owner"]
                if action == "close":
                    check(u==owner)
                    if o["closed"]:
                        return {"role": role}
                    q("UPDATE openings SET closed=1 WHERE id=?",(role,))
                    q("UPDATE applicants SET status='Closed' WHERE role=? AND status IN ('Applied','Invited')",(role,))
                else:
                    check(not o["closed"])
                    candidate = number(d.get("candidate")) if u==owner else u
                    check(candidate not in (o["c"],owner) and not blocked(q,candidate,owner))
                    check(q("SELECT 1 FROM users WHERE id=? AND NOT suspended",(candidate,)).fetchone())
                    prev = q("SELECT status FROM applicants WHERE role=? AND u=?",(role,candidate)).fetchone()
                    old = prev["status"] if prev else None
                    if action in ("apply","invite"):
                        check((action=="invite") == (owner==u) and old in (None,"Withdrawn","Left"))
                        status = "Applied" if u!=owner else "Invited"
                    elif action in ("accept","decline"):
                        check(old == ("Applied" if owner==u else "Invited"))
                        status = "Accepted" if action=="accept" else "Declined"
                    else:
                        check(action=="withdraw" and old==("Invited" if owner==u else "Applied"))
                        status = "Withdrawn"
                    if status in ("Accepted","Applied","Invited"):
                        check(not q("SELECT 1 FROM team WHERE r=? AND u=?",(r,candidate)).fetchone())
                        filled = q("SELECT count(*) n FROM applicants WHERE role=? AND status='Accepted'",(role,)).fetchone()["n"]
                        check(filled<o["seats"], "All positions filled",409)
                    if action in ("apply","invite"):
                        q("INSERT OR REPLACE INTO applicants VALUES(?,?,?,?)",
                          (role,candidate,status,field(d,"pitch",600)))
                    else:
                        q("UPDATE applicants SET status=? WHERE role=? AND u=?",(status,role,candidate))
                    if status=="Accepted":
                        q("INSERT INTO team VALUES(?,?)",(r,candidate))
                        q("""UPDATE applicants SET status='Closed' WHERE u=? AND status IN ('Applied','Invited')
                             AND role IN (SELECT id FROM openings WHERE r=?)""",(candidate,r))
                        if filled+1==o["seats"]:
                            q("UPDATE applicants SET status='Closed' WHERE role=? AND status IN ('Applied','Invited')",(role,))
                    other = candidate if u==owner else owner
                    ids.add(other)
                    notify(q,[other],None,o["title"]+" · "+status)
            if action in ("create","accept","close"):
                ids.update(clients.values())
        await signal(ids)
        return {"role":role}
