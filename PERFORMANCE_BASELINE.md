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

## O1 order response size

100 reserved sale orders (title Book, price 300), 50 proposed pickups (Hall),
measured with compact JSON separators in UTF-8 on the deals array only.
Full 41,185 bytes. Summary 11,685 bytes, down 71.6%. No HTTP compression applied.
The regression in test_pickup_query_count uses a separate fixture with mixed
stages and checks the summary stays below half the full size.

## Pickup coordination

The previous Orders view had no schedule. The new schedule adds no fields or queries
to routine state refreshes. Opening it makes one request with one schedule SELECT
after authentication. It returns active meetings only. No latency claim.

Calendar downloads add one lookup scoped to the selected order when requested.
Routine state payload and query count are unchanged. No new dependency.

P5 · Same synthetic confirmed meeting, 282 bytes without an alarm and 369 bytes
with a 15, 30 or 60 minute display alarm. No extra request or database query.

## Project follow-up
Before and after, switching a project filter uses zero extra API calls.
A single pass through existing rooms indexes project IDs for the current applicant.
No database query or additional state payload.

Conversation shortcuts reuse that index to obtain status and unread counts. Card display
requires no extra network call. Opening chat uses the existing conversation route.

## Project skill coverage
Previously a skill filter, For you sort and card render could each parse the same
project skills. A per-render map now shares each fit across all three operations.
Coverage sorting adds no network requests or database work.

## Skill demand
The chart aggregates distinct skill labels per project only when open, using the
same cached fits. No additional requests. In the six-project fixture, Python
selected three cards and clearing the skill restored all six. No latency claim.

## Marketplace decisions
Previous and new comparisons use zero additional API calls for listing data.
The previous comparison silently displaced an item on fourth selection. Now all
three original IDs survive. Cover images can still generate normal image requests.

The planner sorts eligible saved items by price once when opened. Each subsequent
change scans the choices once for selection and totals. All calculations use
existing listing state, with no extra API call or database write.

Phase 17 uses the existing listing response. Additional price requests per category change stayed at zero by code inspection. Median calculation sorts n prices and bins them into at most six bands. No latency benchmark.

Phase 18 · tests/motion_browser.py, warm Market render and layout, median of 30 in Chromium. Isolated 0a7d354 measured 3.90 ms and the updated build measured 3.85 ms. A concurrent suite run measured 7.30 ms. These are local measurements, with no demonstrated speedup. Pair previews reuse listing data without extra fetches.
