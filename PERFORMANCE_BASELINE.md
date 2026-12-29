# V3 performance

Run python tests/roles_benchmark.py on Python 3.12. One owner, 100 openings,
one application each, temporary SQLite database. One correctness and query count pass,
then median elapsed time over 100 warm calls to teams.openings. Excludes HTTP and rendering.

| Revision | SQL statements | Median |
|---|---:|---:|
| 45f3413 | 101 | 0.826 ms |

Use statement count as the regression gate. Wall time varies by host load.

## R2 paired comparison

Repeated both implementations three times in alternating order on the same seeded database.
Each entry is a median over 100 calls. The median of those medians fell about 6.8%.
The SQL still processes each matching row. This is a local function measurement only.

| Implementation | Statements | Three medians (ms) | Middle value (ms) |
|---|---:|---|---:|
| 70023b0 | 101 | 0.717, 0.702, 0.724 | 0.717 |
| R2 owner aggregation | 1 | 0.612, 0.672, 0.668 | 0.668 |
