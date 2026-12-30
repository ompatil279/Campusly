"""History and acknowledgements. Callers authorize membership before access."""
import re
from fastapi import HTTPException

TABLES = {"team": ("team_messages","r","created"), "order": ("deal_chat","d","stamp")}


def send(q, kind, channel, u, body, nonce, stamp):
    table, key, when = TABLES[kind]
    if nonce is not None:
        if not isinstance(nonce,str) or not re.fullmatch("[a-zA-Z0-9_-]{12,80}",nonce):
            raise HTTPException(422,"Invalid send token")
        row = q(f"""SELECT t.id,t.body FROM channel_keys k JOIN {table} t ON t.id=k.m
                    WHERE kind=? AND channel=? AND k.u=? AND nonce=?""",
                (kind,channel,u,nonce)).fetchone()
        if row:
            if row["body"] != body:
                raise HTTPException(409,"Message already recorded")
            return row["id"], False
    m = q(f"INSERT INTO {table}({key},u,body,{when}) VALUES(?,?,?,?)",
          (channel,u,body,stamp)).lastrowid
    if nonce is not None:
        q("INSERT INTO channel_keys VALUES(?,?,?,?,?)",(kind,channel,u,nonce,m))
    return m, True


def read(q, kind, channel, u, m):
    table, key, _ = TABLES[kind]
    if type(m) is not int or not 0<m<2**63 or not q(
        f"SELECT 1 FROM {table} WHERE id=? AND {key}=?", (m,channel)
    ).fetchone():
        raise HTTPException(422,"Invalid message")
    q("""INSERT INTO channel_reads VALUES(?,?,?,?) ON CONFLICT(kind,channel,u)
         DO UPDATE SET last=max(last,excluded.last)""",(kind,channel,u,m))


def page(q, kind, channel, before):
    table, key, _ = TABLES[kind]
    if not 0<=before<2**63:
        raise HTTPException(422,"Invalid cursor")
    return q(f"""SELECT * FROM {table} WHERE {key}=? AND id<?
                 ORDER BY id DESC LIMIT 50""",(channel,before or 2**63-1)).fetchall()[::-1]
