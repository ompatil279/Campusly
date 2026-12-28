"""Member portfolio projections. Never return private account or agreement fields."""
import io
import json
from textwrap import wrap

import qrcode
from fastapi import Request
from fastapi.responses import Response
from reportlab.pdfgen.canvas import Canvas

SECTIONS = {
    "Education": "college department year graduation education",
    "Skills": "skills interests experience certifications preferences",
    "Links": "github portfolio linkedin",
    "About": "bio headline achievements availability photo",
    "Records": "",
    "Reviews": "",
}
DEFAULT = {"layout":"About", "hidden":["Records"], "visits":0}


def settings(q):
    return {x["u"]:dict(layout=x["layout"], hidden=json.loads(x["hidden"]), visits=x["visits"])
            for x in q("SELECT * FROM passports")}


def visible(profile, config):
    fields = {key for label, section in SECTIONS.items() if label not in config["hidden"]
              for key in section.split()}
    return {k:v for k,v in json.loads(profile).items() if k in fields and v}


def directory(q, out, u):
    prefs = settings(q)
    out["passport"] = prefs.get(u, DEFAULT)
    denied = {x["peer"] for x in q("SELECT CASE WHEN u=? THEN b ELSE u END peer FROM blocks WHERE u=? OR b=?",(u,u,u))}
    for p in out["people"]:
        if p["id"] != u:
            p["profile"] = "{}" if p["id"] in denied else json.dumps(
                visible(p["profile"],prefs.get(p["id"],DEFAULT)))
    out["reviews"] = [v for v in out["reviews"] if v["target"] == u or
                      (v["target"] not in denied and "Reviews" not in prefs.get(v["target"],DEFAULT)["hidden"])]


def project(q, i, config):
    person = q("SELECT name,profile,verified FROM users WHERE id=?", (i,)).fetchone()
    result = dict(name=person["name"],profile=visible(person["profile"],config),
                  verified=person["verified"],layout=config["layout"])
    if "Records" not in config["hidden"]:
        credits = q("""SELECT json_extract(p.terms,'$.title') title,
                    CASE WHEN p.owner=? THEN 'Creator' ELSE 'Contributor' END role
                    FROM spaces s JOIN rooms r ON s.r=r.id JOIN projects p ON p.id=s.p
                    WHERE (r.c=? OR p.owner=?)
                    AND p.state IN ('Completed','Closed') AND p.invite IS NULL""",(i,i,i)).fetchall()
        sales = q("""SELECT l.kind,l.owner,d.stars FROM deals d JOIN listings l ON l.id=d.l
                  WHERE (l.owner=? OR d.u=?) AND d.stage='Completed' AND NOT l.hidden""",(i,i)).fetchall()
        posts = q("SELECT count(*) n FROM listings WHERE owner=? AND kind='Post' AND NOT hidden",(i,)).fetchone()["n"]
        badges = []
        if any(s["owner"] == i and s["kind"] == "Sale" for s in sales):
            badges.append("First Sale")
        if any(s["kind"] == "Rental" for s in sales):
            badges.append("Successful Rental")
        if credits:
            badges.append("First Collaboration")
        ratings = [s["stars"] for s in sales if s["owner"]==i and s["stars"]]
        if len(ratings)>=5 and sum(ratings)/len(ratings)>=4.5:
            badges.append("Trusted Contributor")
        result.update(credits=credits,badges=badges,deals=len(sales),posts=posts)
    if "Reviews" not in config["hidden"]:
        result["reviews"] = [r["body"] for r in q("SELECT body FROM reviews WHERE target=?", (i,))]
    return result


def pdf(data):
    buf = io.BytesIO()
    doc = Canvas(buf)
    y = 786
    lines = [data["name"],"Campusly Passport", "Account verified" if data["verified"] else "Account unverified"]
    lines.extend(f"{k.title()}  ·  {v}" for k,v in data["profile"].items() if k!="photo")
    lines.extend(f"{x['role']}  ·  {x['title']}" for x in data.get("credits",[]))
    lines.extend(data.get("badges",[]))
    lines.extend(data.get("reviews",[]))
    for n, line in enumerate(lines):
        for part in wrap(line, 28 if n==0 else 76):
            if y<60:
                doc.showPage()
                y=786
            doc.setFillColorRGB(0.02,0.29,0.78) if n<2 else doc.setFillColorRGB(.09,.16,.25)
            doc.setFont("Helvetica-Bold" if n<2 else "Helvetica",22 if n==0 else 11)
            doc.drawString(42,y,part)
            y-=27 if n==0 else 17
        y-=7
    doc.save()
    return Response(buf.getvalue(),media_type="application/pdf",
                    headers={"Content-Disposition":"attachment; filename=Campusly-Passport.pdf"})


def install(app,db,user,blocked,check,origin):
    @app.post("/passport/settings")
    def save(d:dict,req:Request):
        with db() as q:
            u = user(q,req)["id"]
            hidden,layout = d.get("hidden"), d.get("layout")
            check(isinstance(hidden,list) and len(hidden)<=len(SECTIONS)
                  and all(isinstance(x,str) and x in SECTIONS for x in hidden)
                  and isinstance(layout,str) and layout in SECTIONS,"Invalid settings",422)
            q("""INSERT INTO passports(u,hidden,layout) VALUES(?,?,?) ON CONFLICT(u)
                 DO UPDATE SET hidden=excluded.hidden,layout=excluded.layout""",(u,json.dumps(hidden),layout))
        return {}

    @app.get("/passport/{i}")
    def show(i:int,req:Request,format:str="member"):
        with db() as q:
            me = user(q,req)
            u = me["id"]
            check(q("SELECT 1 FROM users WHERE id=? AND suspended=0",(i,)).fetchone() and not blocked(q,u,i))
            config = settings(q).get(i,DEFAULT)
            if format=="export":
                check(u==i)
                export = dict(profile=json.loads(me["profile"]),name=me["name"],preferences=config,
                              portfolio=project(q,i,dict(config,hidden=[])))
                return Response(json.dumps(export),media_type="application/json",
                    headers={"Content-Disposition":"attachment; filename=Campusly-Profile.json"})
            if format=="qr":
                buf = io.BytesIO()
                qrcode.make(origin+"/#passport-"+str(i)).save(buf,format="PNG")
                return Response(buf.getvalue(),media_type="image/png")
            data = project(q,i,config)
            if format=="pdf":
                return pdf(data)
            if u==i:
                data["visits"]=config["visits"]
            else:
                q("""INSERT INTO passports VALUES(?,'["Records"]','About',1)
                     ON CONFLICT(u) DO UPDATE SET visits=visits+1""",(i,))
            return data
