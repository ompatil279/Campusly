# V3 performance

Run python tests/roles_benchmark.py on Python 3.12. One owner, 100 openings,
one application each, temporary SQLite database. One correctness and query count pass,
then median elapsed time over 100 warm calls to teams.openings. Excludes HTTP and rendering.

| Revision | SQL statements | Median |
|---|---:|---:|
| 45f3413 | 101 | 0.826 ms |

Use statement count as the regression gate. Wall time varies by host load.
