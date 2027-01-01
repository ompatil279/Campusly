"""Meeting polls. All reads and changes use the team route's transaction."""
import json
from fastapi import HTTPException


def ensure(ok, message, status=422):
    if not ok:
        raise HTTPException(status, message)


def overlaps(q, room, start, minutes):
    return bool(q("""SELECT 1 FROM meetings WHERE r=? AND starts<?
                     AND starts+minutes*60>? LIMIT 1""",
                  (room, start + minutes * 60, start)).fetchone())


def board(q, room, members, now):
    polls = q("""SELECT * FROM meeting_polls WHERE r=? AND expires>?
                 ORDER BY id DESC""", (room, now)).fetchall()
    for poll in polls:
        poll["votes"] = {
            str(v["u"]): json.loads(v["answers"])
            for v in q("SELECT * FROM availability WHERE poll=?", (poll["id"],))
            if v["u"] in members
        }
        poll["slots"] = json.loads(poll["slots"])
        poll["busy"] = [s for s in poll["slots"]
                        if overlaps(q, room, s, poll["minutes"])]
    return polls


def change(q, room, user, owner, members, action, data, now):
    q("DELETE FROM meeting_polls WHERE r=? AND expires<=?", (room, now))
    if action == "poll":
        title = data.get("subject")
        minutes = data.get("minutes")
        slots = data.get("slots")
        ensure(isinstance(title, str) and 0 < len(title.strip()) <= 140,
               "Enter a meeting title up to 140 characters.")
        ensure(type(minutes) is int and 1 <= minutes <= 480, "Check the duration.")
        ensure(isinstance(slots, list) and 2 <= len(slots) <= 6 and
               all(type(s) is int and now < s <= 4102444800 for s in slots)
               and len(set(slots)) == len(slots), "Choose 2–6 distinct future times.")
        ensure(q("SELECT count(*) n FROM meeting_polls WHERE r=?", (room,)).fetchone()["n"] < 8,
               "Close a poll first. Teams can have eight open polls.", 409)
        ensure(sum(not overlaps(q, room, s, minutes) for s in slots) >= 2,
               "Choose at least two times free on the team calendar.", 409)
        q("""INSERT INTO meeting_polls(r,author,subject,minutes,slots,expires)
             VALUES(?,?,?,?,?,?)""",
          (room, user, title.strip(), minutes, json.dumps(sorted(slots)), max(slots)))
        return "Vote on meeting times · " + title.strip()

    key = data.get("id")
    ensure(type(key) is int and 0 < key < 2**53, "Invalid poll.")
    poll = q("SELECT * FROM meeting_polls WHERE r=? AND id=?", (room, key)).fetchone()
    ensure(poll, "Poll closed or expired. Refresh the team.", 409)
    slots = json.loads(poll["slots"])
    if action == "vote":
        answers = data.get("answers")
        ensure(isinstance(answers, list) and len(answers) == len(slots)
               and all(a in ("yes", "maybe", "no") for a in answers),
               "Answer for each time.")
        previous = q("SELECT answers FROM availability WHERE poll=? AND u=?",
                     (key, user)).fetchone()
        ensure(data.get("previous") == (json.loads(previous["answers"]) if previous else None),
               "Your answers changed. Reopen the poll.", 409)
        q("INSERT OR REPLACE INTO availability VALUES(?,?,?)", (key, user, json.dumps(answers)))
        q("UPDATE meeting_polls SET revision=revision+1 WHERE id=?", (key,))
        return None

    ensure(user in (owner, poll["author"]), "Only the organizer or creator can do this.", 403)
    ensure(data.get("revision") == poll["revision"] and data.get("members") == sorted(members),
           "Votes or team changed. Refresh before confirming.", 409)
    if action == "bookPoll":
        start = data.get("starts")
        ensure(type(start) is int and start in slots and start > now, "Select a future option.")
        ensure(not overlaps(q, room, start, poll["minutes"]), "Time already booked.", 409)
        ensure(any(v["u"] in members and json.loads(v["answers"])[slots.index(start)] == "yes"
                   for v in q("SELECT * FROM availability WHERE poll=?", (key,))),
               "At least one member must be available.")
        q("INSERT INTO meetings(r,author,subject,starts,minutes) VALUES(?,?,?,?,?)",
          (room, user, poll["subject"], start, poll["minutes"]))
        message = "Meeting scheduled · "
    else:
        ensure(action == "closePoll", "Unknown action.")
        message = "Poll cancelled · "
    q("DELETE FROM meeting_polls WHERE id=?", (key,))
    return message + poll["subject"]
