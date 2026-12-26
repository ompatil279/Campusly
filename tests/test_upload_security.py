"""Upload screening regression tests; run with unittest discover -s tests."""
import ast
import sqlite3
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock
from pathlib import Path
import unittest

# Load the pure validator without starting the server or creating a database.
source = Path(__file__).resolve().parents[1] / "server.py"
tree = ast.parse(source.read_text(encoding="utf-8"))
validator = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                 and n.name == "upload_content_matches")
namespace = {"Path": Path}
exec(compile(ast.Module(body=[validator], type_ignores=[]), str(source), "exec"), namespace)
matches = namespace["upload_content_matches"]


class UploadScreeningTests(unittest.TestCase):
    def test_recognized_headers(self):
        cases = [
            ("a.PDF", b"%PDF-1.7"),
            ("a.png", b"\x89PNG\r\n\x1a\n"),
            ("a.jpg", b"\xff\xd8\xff"),
            ("a.jpeg", b"\xff\xd8\xff"),
            ("a.webm", b"\x1a\x45\xdf\xa3"),
            ("a.mp4", b"\x00\x00\x00\x10ftypisom0000"),
            ("a.txt", "Learning notes\n".encode("utf-8")),
        ]
        for name, data in cases:
            with self.subTest(name=name):
                self.assertTrue(matches(name, data))

    def test_rejected_content(self):
        cases = [
            ("a.pdf", b"not a PDF"),
            ("a.png", b"%PDF-1.7"),
            ("a.jpg", b""),
            ("a.webm", b"\x1a\x45"),
            ("a.mp4", b"\x00\x00\x00\x20ftypisom0000"),
            ("a.txt", b"abc\x00"),
            ("a.txt", b"\xff"),
            ("a.txt", b""),
            ("a.exe", b"%PDF-1.7"),
        ]
        for name, data in cases:
            with self.subTest(name=name, data=data):
                self.assertFalse(matches(name, data))


class DownloadAccess(unittest.TestCase):
    def setUp(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        conn.executescript((source.parent / "001.sql").read_text(encoding="utf-8"))
        conn.executescript("""
            INSERT INTO users(id) VALUES (1),(2),(3);
            INSERT INTO sessions VALUES ('owner',1,99),('peer',2,99),('other',3,99);
            INSERT INTO projects(id,owner,state,invite) VALUES
                (1,1,'Published',NULL),(2,1,'Draft',NULL),(3,1,'Published',2);
            INSERT INTO rooms(id,p,c) VALUES (1,1,2);
            INSERT INTO files(id,p,r,name,content) VALUES
                (1,1,1,'chat.txt',X'41'),(2,2,NULL,'draft.txt',X'42'),
                (3,3,NULL,'invite.txt',X'43'),(4,1,NULL,'public.txt',X'44');
        """)
        self.reads = []
        def record(action, table, column, *_):
            if action == sqlite3.SQLITE_READ and (table, column) == ("files", "content"):
                self.reads.append(column)
            return sqlite3.SQLITE_OK

        conn.set_authorizer(record)
        # Exercise the production handler and policy functions with a stub HTTP boundary.
        names = {"check", "user", "room", "parties", "project", "download"}
        nodes = [n for n in ast.parse(source.read_text(encoding="utf-8")).body
                 if isinstance(n, ast.FunctionDef) and n.name in names]
        for node in nodes:
            node.decorator_list = []
        env = dict(Request=object, HTTPException=PermissionError, Response=Mock(),
                   db=lambda: nullcontext(conn.execute), now=lambda: 10, digest=str)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), env)
        self.download = env["download"]
        self.response = env["Response"]

    def test_denied_requests_do_not_read_file_bytes(self):
        for token, item, status in [("", 1, 401), ("other", 1, 403), ("peer", 2, 403),
                                    ("other", 3, 403), ("owner", 99, 403)]:
            with self.subTest(token=token, item=item):
                with self.assertRaises(PermissionError) as error:
                    self.download(item, SimpleNamespace(cookies={"pact": token}))
                self.assertEqual(error.exception.args[0], status)
                self.assertEqual(self.reads, [])
                self.response.assert_not_called()

    def test_authorized_downloads_are_private_attachments(self):
        for token, item, data in [("owner", 1, b"A"), ("peer", 1, b"A"), ("owner", 2, b"B"),
                                  ("peer", 3, b"C"), ("other", 4, b"D")]:
            with self.subTest(token=token, item=item):
                self.download(item, SimpleNamespace(cookies={"pact": token}))
                args, kwargs = self.response.call_args
                self.assertEqual(args, (data,))
                headers = kwargs["headers"]
                self.assertEqual(headers["Cache-Control"], "private, no-store")
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                self.assertTrue(headers["Content-Disposition"].startswith("attachment;"))


if __name__ == "__main__":
    unittest.main()
