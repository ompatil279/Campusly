"""Single-worker SQLite transactions and ordered, atomic startup migrations."""
import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS=("001.sql","002.sql","003.sql","004.sql","005.sql")


@contextmanager
def db():
    c=sqlite3.connect(os.getenv("DATABASE","pact.db"),timeout=10)
    c.row_factory=lambda cursor,row:dict(zip([i[0] for i in cursor.description],row))
    c.execute("PRAGMA foreign_keys=ON")
    try:
        with c:
            c.execute("BEGIN IMMEDIATE")
            yield c.execute
    finally:
        c.close()


def migrate():
    with db() as q:
        previous=q("PRAGMA user_version").fetchone()["user_version"]
        if not 0<=previous<=len(MIGRATIONS):
            raise RuntimeError("Unsupported database version")
        for version,name in enumerate(MIGRATIONS[previous:],previous+1):
            # executescript would commit the existing transaction before the DDL.
            statement=""
            for char in Path(__file__).with_name(name).read_text(encoding="utf-8"):
                statement+=char
                if char==";" and sqlite3.complete_statement(statement):
                    q(statement)
                    statement=""
            if statement.strip():
                raise RuntimeError("Incomplete migration "+name)
            if q("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError("Migration failed foreign key checks")
            q(f"PRAGMA user_version={version}")
    if previous!=len(MIGRATIONS):
        logging.getLogger("uvicorn.error").info(json.dumps(
            dict(event="schema_upgrade",previous=previous,version=len(MIGRATIONS))))
