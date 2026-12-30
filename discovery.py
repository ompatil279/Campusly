"""Bounded product search with a stable newest-first cursor."""
from datetime import date
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(default="", max_length=90)
    kind: Literal["", "Sale", "Rental", "Exchange", "Wanted", "Group buy"] = ""
    category: str = Field(default="", max_length=80)
    condition: str = Field(default="", max_length=40)
    pickup: str = Field(default="", max_length=100)
    minimum: int = Field(default=0, ge=0, le=99999999)
    maximum: int = Field(default=99999999, ge=0, le=99999999)
    college: str = Field(default="", max_length=1999)


def validate(data):
    try:
        f = Filters.model_validate(data)
    except ValidationError:
        raise HTTPException(422, "Check your filters")
    if f.minimum > f.maximum:
        raise HTTPException(422, "The maximum must be at least the minimum")
    return f


def search(q, user_id, data):
    f = validate(data.get("filters", {}))
    before = data.get("before", 2**63 - 1)
    if type(before) is not int or not 0 < before < 2**63:
        raise HTTPException(422, "Invalid cursor")
    rows = q(
        """SELECT l.id FROM listings l JOIN users u ON u.id=l.owner
        WHERE l.hidden=0 AND u.suspended=0 AND l.state='Open' AND l.expires>=?
        AND l.kind IN ('Sale','Rental','Exchange','Wanted','Group buy')
        AND NOT EXISTS (SELECT 1 FROM blocks WHERE (u=? AND b=l.owner)
                        OR (b=? AND u=l.owner))
        AND l.id<? AND l.price BETWEEN ? AND ?
        AND (?='' OR l.kind=?) AND (?='' OR l.category=?)
        AND (?='' OR json_extract(l.details,'$.condition')=?)
        AND (?='' OR (trim(json_extract(u.profile,'$.college'))=?
             AND NOT coalesce(json_extract(l.details,'$.private'),0) AND (l.owner=? OR NOT EXISTS (SELECT 1 FROM passports p, json_each(p.hidden) h
                    WHERE p.u=l.owner AND h.value='Education'))))
        AND (?='' OR instr(lower(json_extract(l.details,'$.location')),lower(?))>0)
        AND instr(lower(l.title || ' ' || l.description),lower(?))>0
        ORDER BY l.id DESC LIMIT 13""",
        (date.today().isoformat(), user_id, user_id, before, f.minimum, f.maximum,
         f.kind, f.kind, f.category, f.category, f.condition, f.condition,
         f.college, f.college, user_id, f.pickup, f.pickup, f.query),
    ).fetchall()
    return {"ids": [x["id"] for x in rows[:12]], "next": rows[11]["id"] if len(rows) > 12 else None}
