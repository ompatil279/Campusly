"""Run against synthetic data only. BASE_SCHEMA can point to a checkout of main's 001.sql."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database


class Recovery(unittest.TestCase):
    def test_upgrade_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            old,backup,restored=[Path(tmp)/x for x in ("old.db","backup.db","restored.db")]
            with sqlite3.connect(old) as c:
                if os.getenv("BASE_SCHEMA"):
                    c.executescript(Path(os.environ["BASE_SCHEMA"]).read_text())
                else:
                    c.executescript(Path("001.sql").read_text().split("CREATE TABLE IF NOT EXISTS previews")[0])
                c.execute("INSERT INTO users(name) VALUES('Sample')")
            c.close()

            def manage(source,*args):
                return subprocess.run([sys.executable,"manage.py",*args],capture_output=True,
                                      env={**os.environ,"DATABASE":str(source)}).returncode

            self.assertEqual(manage(old,"backup",backup),0)
            self.assertNotEqual(manage(old,"backup",backup),0)
            with patch.dict(os.environ,DATABASE=str(old)):
                with patch.object(database,"MIGRATIONS",("001.sql","missing.sql")):
                    with self.assertRaises(FileNotFoundError):
                        database.migrate()
                with database.db() as q:
                    self.assertEqual(q("PRAGMA user_version").fetchone()["user_version"],0)
                    self.assertFalse(q("SELECT name FROM sqlite_master WHERE name='clubs'").fetchone())
                for _ in range(2):
                    subprocess.run([sys.executable,"-c","import server"],check=True)
                with database.db() as q:
                    q("INSERT INTO alert_settings VALUES(1,'Instant',NULL,NULL)")
                    with self.assertRaises(sqlite3.IntegrityError):
                        q("INSERT INTO alert_settings VALUES(99,'Instant',NULL,NULL)")
                database.migrate()
                with database.db() as q:
                    self.assertEqual(q("SELECT frequency FROM alert_settings").fetchone()["frequency"],"Instant")
                    self.assertEqual(q("SELECT name FROM users").fetchone()["name"],"Sample")
                    self.assertEqual(q("PRAGMA user_version").fetchone()["user_version"],len(database.MIGRATIONS))
            self.assertEqual(manage(backup,"restore",restored),0)
            self.assertEqual(manage(restored,"check"),0)
            with sqlite3.connect(restored) as c:
                self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0],0)
                self.assertEqual(c.execute("SELECT name FROM users").fetchone()[0],"Sample")
            c.close()

    def test_variant_upgrade(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,DATABASE=tmp+"/pre.db"):
            with patch.object(database,"MIGRATIONS",database.MIGRATIONS[:3]):
                database.migrate()
                with database.db() as q:
                    q("INSERT INTO users(id) VALUES(1),(2)")
                    q("""INSERT INTO listings VALUES(1,1,'Group buy','Club','Tees','Apparel',
                         90,'{"target":5}','2099-04-01',0,'Closed',0,0)""")
                    q("INSERT INTO interests VALUES(1,2,'join',3)")
                    q("INSERT INTO group_choices VALUES(1,2,'L','Indigo','Sample')")
                    q("INSERT INTO group_batches VALUES(1,3,80)")
            database.migrate()
            database.migrate()
            with database.db() as q:
                self.assertEqual(q("SELECT u,qty,size,colour,custom FROM group_lines").fetchall(),
                                 [dict(u=2,qty=3,size="L",colour="Indigo",custom="Sample")])
                self.assertEqual(q("SELECT unit_price FROM group_batches").fetchone()["unit_price"],80)
