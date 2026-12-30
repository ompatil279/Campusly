"""Local operator tool. Run only with authorized access to the database."""

import argparse, sqlite3, os
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=["backup", "restore", "promote", "demote", "check"])
parser.add_argument("target", nargs="?")
args = parser.parse_args()
file = Path(os.getenv("DATABASE", "pact.db")).resolve(strict=True)
with sqlite3.connect(file) as db:
    if args.command == "check":
        if (
            db.execute("pragma integrity_check").fetchone() != ("ok",)
            or db.execute("pragma foreign_key_check").fetchall()
        ):
            raise SystemExit("Integrity checks failed")
        print("Integrity and foreign keys OK")
    elif args.command in ("backup", "restore"):
        if db.execute("pragma integrity_check").fetchone()!=("ok",) or db.execute("pragma foreign_key_check").fetchone():
            raise SystemExit("Source failed integrity checks")
        if not args.target:
            raise SystemExit("Provide a new destination path")
        path = Path(args.target)
        path.touch(mode=0o600, exist_ok=False)
        with sqlite3.connect(path) as dest:
            db.backup(dest)
            if dest.execute("pragma integrity_check").fetchone()!=("ok",) or dest.execute("pragma foreign_key_check").fetchone():
                raise SystemExit("Destination failed integrity checks")
    else:
        if not args.target:
            raise SystemExit("Provide an account email")
        row = db.execute(
            "select id from users where email=? and suspended=0", (args.target.lower(),)
        ).fetchone()
        if not row:
            raise SystemExit("Account unavailable")
        db.execute(
            "update users set admin=? where id=?", (args.command == "promote", row[0])
        )
        db.execute("delete from sessions where u=?", row)
        db.execute(
            "insert into audit values(NULL,?,?,?,strftime('%s','now'))",
            (row[0], args.command, row[0]),
        )
