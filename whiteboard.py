"""A room's cursor advances once per write. Send a live ID set to reconcile deletes."""
import json
from fastapi import HTTPException


def require(ok, message="Invalid board object", code=422):
    if not ok:
        raise HTTPException(code, message)


def coord(v, limit):
    require(type(v) is int and 0 <= v <= limit)
    return v


def content(data):
    color = data.get("color")
    require(color in ("blue", "rose", "mint", "gold"))
    if data.get("kind") == "note":
        body = data.get("text")
        require(isinstance(body, str) and 1 <= len(body.strip()) <= 80, "Use 1 to 80 characters")
        return dict(kind="note", text=body.strip(), color=color,
                    x=coord(data.get("x"), 800), y=coord(data.get("y"), 470))
    points = data.get("points")
    require(data.get("kind") == "ink" and isinstance(points, list) and 2 <= len(points) <= 256)
    for point in points:
        require(isinstance(point, list) and len(point) == 2)
        coord(point[0], 1024)
        coord(point[1], 600)
    return dict(kind="ink", color=color, points=points)


def version(q, room):
    current = q("SELECT version FROM board_versions WHERE r=?", (room,)).fetchone()
    return current["version"] if current else 0


def snapshot(q, room, since):
    current = version(q, room)
    require(0 <= since <= current, "Reopen the board to refresh", 409)
    if since == current:
        return dict(version=current)
    ids = [o["id"] for o in q("SELECT id FROM board_objects WHERE r=?", (room,))]
    changes = q("""SELECT id,author,version,content FROM board_objects
                   WHERE r=? AND version>? ORDER BY version""", (room,since)).fetchall()
    for obj in changes:
        obj.update(json.loads(obj.pop("content")))
    return dict(version=current, ids=ids, changes=changes)


def write(q, room, user, owner, data):
    action = data.get("op")
    require(action in ("add","move","remove"))
    stamp = version(q,room) + 1
    if action == "add":
        obj = content(data)
        count = q("SELECT count(*) n FROM board_objects WHERE r=?", (room,)).fetchone()["n"]
        require(count < 160, "Board full. Remove an object to continue.", 409)
        q("INSERT INTO board_objects(r,author,version,content) VALUES(?,?,?,?)",
          (room,user,stamp,json.dumps(obj)))
    else:
        key = coord(data.get("id"), 2**53-1)
        row = q("SELECT * FROM board_objects WHERE r=? AND id=?", (room,key)).fetchone()
        require(row and type(data.get("version")) is int and data["version"] == row["version"],
                "Someone changed this object. Try again.", 409)
        if action == "remove":
            require(user in (row["author"],owner), "Only the author or team owner can remove this", 403)
            q("DELETE FROM board_objects WHERE id=?", (key,))
        else:
            obj = json.loads(row["content"])
            require(obj["kind"] == "note", "Only notes can move")
            obj.update(x=coord(data.get("x"),800), y=coord(data.get("y"),470))
            q("UPDATE board_objects SET version=?,content=? WHERE id=?", (stamp,json.dumps(obj),key))
    q("INSERT INTO board_versions VALUES(?,?) ON CONFLICT(r) DO UPDATE SET version=excluded.version",
      (room,stamp))
