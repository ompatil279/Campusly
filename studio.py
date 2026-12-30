"""Workspace task relationships are immutable after creation."""
from datetime import date
from fastapi import HTTPException


def board(q, r):
    return q("""SELECT t.*,coalesce(p.priority,'Normal') priority,p.parent,p.prerequisite,p.milestone
                FROM tasks t LEFT JOIN task_plan p ON p.task=t.id WHERE t.r=? ORDER BY t.id""",
             (r,)).fetchall()


def add(q, r, d, body, number, require):
    priority = d.get("priority","Normal")
    require(priority in ("High","Normal","Low"))
    due = d.get("due") or ""
    if due:
        try:
            due = date.fromisoformat(due).isoformat()
        except (ValueError, TypeError):
            raise HTTPException(422, "Choose a valid task date")
    milestone = d.get("milestone","No")
    require(milestone in ("Yes","No"))
    require(milestone != "Yes" or due, "Choose a milestone date")
    parent = number(d["parent"]) if d.get("parent") else None
    prior = number(d["prerequisite"]) if d.get("prerequisite") else None
    # A new subtask cannot require its own parent, directly or transitively.
    require(not parent or not prior, "Set the dependency on the parent task")
    if parent or prior:
        target = q("""SELECT status FROM tasks t LEFT JOIN task_plan p ON p.task=t.id
                      WHERE t.r=? AND t.id=? AND p.parent IS NULL""", (r,parent or prior)).fetchone()
        require(target and (not parent or target["status"] != "Done"), "Choose a valid parent or dependency")
    task = q("INSERT INTO tasks(r,body,due,status) VALUES(?,?,?,'To do')",
             (r,body,due)).lastrowid
    q("INSERT INTO task_plan VALUES(?,?,?,?,?)", (task,priority,parent,prior,int(milestone=="Yes")))
    return task


def move(q, r, i, status, check):
    tasks = {t["id"]: t for t in board(q,r)}
    check(i in tasks)
    task = tasks[i]
    if status != "To do":
        prior = tasks[task["parent"] or i]["prerequisite"]
        check(not prior or tasks[prior]["status"] == "Done", "Finish the prerequisite first", 409)
    if status == "Done":
        check(all(t["status"] == "Done" for t in tasks.values() if t["parent"] == i),
              "Finish all subtasks first", 409)
    else:
        check(not task["parent"] or tasks[task["parent"]]["status"] != "Done",
              "Reopen the parent first", 409)
        check(all(t["status"] == "To do" for t in tasks.values()
                  if tasks[t["parent"] or t["id"]]["prerequisite"] == i),
              "Move dependent tasks back to To do first", 409)
    q("UPDATE tasks SET status=? WHERE r=? AND id=?", (status,r,i))
