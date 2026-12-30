"""Check owner-only recruitment data and SQL statement count."""
import os
import tempfile
import unittest
from unittest.mock import patch

from roles_benchmark import seed


class Openings(unittest.TestCase):
    def test_owner_projection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, DATABASE=tmp + "/test.db"):
            import server
            import teams

            server.migrate()
            with server.db() as q:
                seed(q, 100)
                q("INSERT INTO users(name) VALUES('Blocked'),('Blocking'),('Suspended')")
                q("UPDATE users SET suspended=1 WHERE id=6")
                q("INSERT INTO blocks VALUES(1,4),(5,1)")
                for user in (4, 5, 6):
                    q("INSERT INTO applicants VALUES(1,?,'Applied','Private')", (user,))
                q("DELETE FROM applicants WHERE role=2")
                calls = []

                def counted(*args):
                    calls.append(args[0])
                    return q(*args)

                rows = teams.openings(counted, 1)
                self.assertEqual(len(calls), 1)
                self.assertEqual([r["id"] for r in rows], list(range(100, 0, -1)))
                for row in rows:
                    expected = dict(u=3, status="Applied", pitch=f"Pitch {row['id']}")
                    self.assertEqual(row["applicants"], [] if row["id"] == 2 else [expected])
                for user in (2, 3):
                    public = teams.openings(q, user)
                    self.assertEqual(len(public), 100)
                    for row in public:
                        self.assertNotIn("applicants", row)
                        self.assertNotIn("applicant_json", row)
                self.assertEqual(public[-1]["mine"], "Applied")
