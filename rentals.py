"""Rental schedule in campus wall time, with exclusive end boundaries."""
from datetime import datetime, timedelta


def window(d, expires, day, valid):
    start, end = day(d.get("starts")), day(d.get("ends"))
    valid(start <= end <= expires, "Dates outside the listing window")
    first, last = map(datetime.fromisoformat, (start, end))
    unit = d.get("unit", "Day")
    valid(unit in ("Day", "Hour") and end < "9999-12-31")
    if unit == "Hour":
        hours = [str(d.get(k)) for k in ("pickup_hour", "return_hour")]
        valid(all(h in [str(i) for i in range(24)] for h in hours), "Choose whole hours")
        first = first.replace(hour=int(hours[0]))
        last = last.replace(hour=int(hours[1]))
        valid(first >= datetime.now(), "Choose a future pickup hour")
        units = int((last - first).total_seconds() // 3600)
    else:
        last += timedelta(days=1)
        units = (last - first).days
    valid(units > 0, "Return must follow pickup")
    return (first.isoformat(timespec="minutes"), last.isoformat(timespec="minutes"), units, unit)


def calendar(q, i):
    return q("""SELECT coalesce(t.begins,d.starts||'T00:00') begins,
                  coalesce(t.until_at,date(d.ends,'+1 day')||'T00:00') until_at, NULL block
                FROM deals d LEFT JOIN rental_terms t ON t.d=d.id
                WHERE d.l=? AND d.stage IN ('Booked','Reserved','Borrowed','Returning')
                UNION ALL SELECT begins,until_at,id FROM rental_blocks WHERE l=? ORDER BY begins""",
             (i, i)).fetchall()


def available(q, i, first, last, valid):
    valid(not any(first < row["until_at"] and row["begins"] < last
                  for row in calendar(q, i)), "Dates unavailable. Refresh the calendar.", 409)


def expire(q):
    # Uncollected bookings release even if only one party checked in.
    q("""UPDATE deals SET stage='Expired' WHERE stage='Booked' AND id IN
         (SELECT d FROM rental_terms WHERE until_at<=?)""", (datetime.now().isoformat(),))


def remind(q, notify):
    recipients = set()
    due = q("""SELECT d.id,d.u,l.owner,l.title,
            coalesce(t.until_at,date(d.ends,'+1 day')||'T00:00') deadline
            FROM deals d JOIN listings l ON l.id=d.l LEFT JOIN rental_terms t ON d.id=t.d
            WHERE d.stage='Borrowed' AND NOT EXISTS
            (SELECT 1 FROM return_reminders WHERE d=d.id)""").fetchall()
    for row in due:
        deadline = datetime.fromisoformat(row["deadline"])
        if deadline > datetime.now() + timedelta(hours=24):
            continue
        q("INSERT INTO return_reminders VALUES(?)", (row["id"],))
        parties = {row["owner"], row["u"]}
        recipients.update(parties)
        notify(q, parties, None, f"Rental return due by {deadline:%d %b %H:%M} · {row['title']}")
    return recipients
