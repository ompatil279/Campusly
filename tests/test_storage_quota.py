import ast
import sqlite3
import unittest
from pathlib import Path

tree = ast.parse((Path(__file__).resolve().parents[1] / "server.py").read_text())
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {"storage_usage", "enforce_storage_quota", "check"}]
env = {"HTTPException": PermissionError}
exec(compile(ast.Module(body=nodes, type_ignores=[]), "<quota>", "exec"), env)

class StorageQuotaTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        self.q = self.conn.execute
        self.q("CREATE TABLE files(u INTEGER, content BLOB)")

    def test_count_and_isolation(self):
        self.conn.executemany("INSERT INTO files VALUES(?,?)", [(1,b"x")]*99)
        env["enforce_storage_quota"](self.q,1,1)
        self.q("INSERT INTO files VALUES(1, X'41')")
        with self.assertRaises(PermissionError) as error:
            env["enforce_storage_quota"](self.q,1,1)
        self.assertEqual(error.exception.args[0],413)
        env["enforce_storage_quota"](self.q,2,1)
        self.assertEqual(env["storage_usage"](self.q,2)["files"],0)

    def test_byte_boundary(self):
        self.q("INSERT INTO files VALUES(1, zeroblob(95000000))")
        env["enforce_storage_quota"](self.q,1,5000000)
        with self.assertRaises(PermissionError):
            env["enforce_storage_quota"](self.q,1,5000001)
        self.q("DELETE FROM files WHERE u=1")
        self.assertEqual(env["storage_usage"](self.q,1)["bytes"],0)
