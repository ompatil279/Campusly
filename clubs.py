"""A moderator must approve the club's owner before publication."""
from fastapi import Request
from urllib.parse import urlsplit


def install(app,db,user,field,check,number,blocked,notify,signal,throttle):
    @app.get("/clubs")
    def directory(req:Request):
        with db() as q:
            me=user(q,req)
            u=me["id"]
            clubs=q("""SELECT c.id,c.owner,c.name,c.about,c.committee,c.approved IS NOT NULL active,
                m.role,m.accepted,CASE WHEN c.owner=? OR m.accepted THEN c.document END document
                FROM clubs c JOIN users a ON a.id=c.owner LEFT JOIN club_members m ON m.club=c.id AND m.u=?
                WHERE NOT a.suspended AND (c.approved IS NOT NULL OR c.owner=? OR ?)
                AND NOT EXISTS(SELECT 1 FROM blocks WHERE (u=? AND b=c.owner) OR (u=c.owner AND b=?))
                ORDER BY c.id DESC""",(u,u,u,me["admin"],u,u)).fetchall()
            for c in clubs:
                if c["owner"]==u:
                    c["members"]=q("""SELECT m.u,m.role,m.accepted FROM club_members m JOIN users a ON m.u=a.id
                        WHERE club=? AND NOT a.suspended AND NOT EXISTS(SELECT 1 FROM blocks
                        WHERE (u=? AND b=m.u) OR (u=m.u AND b=?))""",(c["id"],u,u)).fetchall()
                c["posts"]=[r["l"] for r in q("""SELECT l FROM club_posts JOIN listings ON id=l
                    WHERE club=? AND NOT hidden ORDER BY l DESC LIMIT 30""",(c["id"],)).fetchall()]
            return clubs

    @app.post("/clubs/{action}")
    async def change(action:str,req:Request,d:dict):
        with db() as q:
            me=user(q,req)
            u=me["id"]
            throttle("club"+str(u),40)
            ids={u}
            if action=="request":
                i=q("""INSERT OR IGNORE INTO clubs(owner,name,about,committee)
                     VALUES(?,?,?,?)""",(u,field(d,"name",80),field(d,"about",800),field(d,"committee",500)))
                check(i.rowcount,"Already requested",409)
                return dict(id=i.lastrowid)
            i=number(d.get("id"))
            c=q("""SELECT c.* FROM clubs c JOIN users a ON a.id=c.owner
                   WHERE c.id=? AND NOT a.suspended""",(i,)).fetchone()
            check(c and not blocked(q,u,c["owner"]))
            owner=c["owner"]
            own=owner==u
            if action in ("approve","revoke"):
                check(me["admin"] and not own)
                q("UPDATE clubs SET approved=? WHERE id=?",(u if action=="approve" else None,i))
                ids.add(owner)
            elif action=="leave":
                check(q("DELETE FROM club_members WHERE club=? AND u=?",(i,u)).rowcount)
            else:
                check(c["approved"])
                if action=="apply":
                    role=field(d,"role",12)
                    check(not own and role in ("Member","Volunteer"))
                    check(q("INSERT OR IGNORE INTO club_members(club,u,role) VALUES(?,?,?)",
                            (i,u,role)).rowcount,"Already applied",409)
                    ids.add(owner)
                elif action=="document":
                    check(own)
                    link=field(d,"link",500) if d.get("link") else ""
                    if link:
                        try:
                            url=urlsplit(link)
                            check(url.scheme=="https" and url.hostname and not url.username and "\\" not in link)
                        except ValueError:
                            check(False,"Invalid link",422)
                    q("UPDATE clubs SET document=? WHERE id=?",(link,i))
                else:
                    check(own and action in ("accept","remove"))
                    target=number(d.get("member"))
                    check(not blocked(q,u,target))
                    sql=("UPDATE club_members SET accepted=1 WHERE accepted=0 AND" if action=="accept"
                         else "DELETE FROM club_members WHERE")
                    check(q(sql+" club=? AND u=?",(i,target)).rowcount)
                    ids.add(target)
            notify(q,ids-{u},None,"Club update · "+c["name"]+" · "+action)
        await signal(ids)
        return {}
