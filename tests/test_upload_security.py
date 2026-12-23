"""Upload screening regression tests; run with unittest discover -s tests."""
import ast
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


if __name__ == "__main__":
    unittest.main()
