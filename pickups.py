"""Optional meeting for reserved orders. Only the buyer sees the code."""
from datetime import UTC, datetime
import secrets


def schedule(q, u, order_id=None):
    scope = " AND d.id=?" if order_id is not None else ""
    params = (u, u, u) if order_id is None else (u, u, u, order_id)
    return q("""SELECT d.id, l.title, p.place, p.meeting, p.status, p.version,
                       p.proposed != ? AND p.status='Proposed' AS needs_reply
                FROM pickups p JOIN deals d ON d.id=p.d JOIN listings l ON l.id=d.l
                WHERE (d.u=? OR l.owner=?) AND d.stage IN ('Reserved','Booked')
                  AND p.status IN ('Proposed','Agreed')
                  AND NOT EXISTS (SELECT 1 FROM blocks WHERE
                      (u=d.u AND b=l.owner) OR (u=l.owner AND b=d.u))
                """ + scope + " ORDER BY p.meeting, d.id", params).fetchall()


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


def calendar_event(meeting, reminder=0):
    """Use floating local time, matching the campus time entered by the participants."""
    def escape(value):
        return (value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
                .replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n"))

    def fold(line):
        # Keep physical lines within 75 octets, including the continuation space.
        part = ""
        for char in line:
            if len((part + char).encode()) > 75:
                yield part
                part = " "
            part += char
        yield part

    start = datetime.strptime(meeting["meeting"], "%Y-%m-%dT%H:%M")
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Campusly//Pickups//EN",
        "BEGIN:VEVENT", f"UID:pickup-{meeting['id']}@campusly",
        f"SEQUENCE:{meeting['version']}", datetime.now(UTC).strftime("DTSTAMP:%Y%m%dT%H%M%SZ"),
        start.strftime("DTSTART:%Y%m%dT%H%M%S"), "CLASS:PRIVATE",
        "SUMMARY:Pickup - " + escape(meeting["title"]), "LOCATION:" + escape(meeting["place"]),
    ]
    if reminder:
        lines.extend(["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-PT{reminder}M",
                      "DESCRIPTION:Campusly pickup", "END:VALARM"])
    lines.extend(["END:VEVENT", "END:VCALENDAR"])
    return "".join(part + "\r\n" for line in lines for part in fold(line))
