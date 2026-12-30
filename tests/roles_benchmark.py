"""Run directly to measure the owner view on a disposable database."""
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path


def seed(q, count):
    q("INSERT INTO users(name) VALUES('Owner'),('Partner'),('Applicant')")
    q("INSERT INTO projects(owner,state) VALUES(1,'In progress')")
    q("INSERT INTO rooms(p,c) VALUES(1,2)")
    q("INSERT INTO spaces(p,r) VALUES(1,1)")
    for role in range(1, count + 1):
        q("""INSERT INTO openings(r,owner,title,activity,skills,hours,seats)
             VALUES(1,1,'Designer','Research','UX','Weekends',2)""")
        q("INSERT INTO applicants VALUES(?,3,'Applied',?)", (role, f"Pitch {role}"))


def measure(q, read):
    statements = 0

    def counted(*args):
        nonlocal statements
        statements += 1
        return q(*args)

    rows = read(counted, 1)
    assert len(rows) == 100
    assert all(row["applicants"][0]["pitch"] == f"Pitch {row['id']}" for row in rows)
    samples = []
    for _ in range(100):
        start = time.perf_counter()
        read(q, 1)
        samples.append((time.perf_counter() - start) * 1000)
    print(f"{statements} statements, median {statistics.median(samples):.3f} ms")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE"] = str(Path(tmp) / "test.db")
        import server
        import teams

        with server.db() as query:
            seed(query, 100)
            measure(query, teams.openings)
