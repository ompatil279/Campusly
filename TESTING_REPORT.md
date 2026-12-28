# Local validation · 27 December 2026

Python 3.12.16, FastAPI, temporary SQLite databases and headless Chromium. All accounts and listings used for testing are synthetic, isolated from application data. Browser checks use separate contexts. The [predefined workflow list](FEATURE_ROADMAP.md) is the denominator.

| # | Transition | Evidence | Result |
| --- | --- | --- | --- |
| 1 | Register and complete a profile | exchange_browser.py fills and reloads 16 fields | Pass |
| 2 | List and confirm a purchase | exchange_browser.py and test_order check distinct handoffs, competing offers and completion | Pass for handoff only |
| 3 | Wanted post and seller response | test_modes checks requester receipt of the offer | Pass |
| 4 | Project and proposal | browser.py checks the first version | Pass |
| 5 | Negotiate and agree | browser.py and test_negotiation check a counteroffer and two approvals of the same version | Pass |
| 6 | Two-user live chat | Both browser flows check receipt without refreshing the conversation | Pass |
| 7 | Assignment and completion | test_negotiation covers a task, submission, revision, approval, review and closure | Pass |
| 8 | Service and review | test_modes rejects early reviews and records the final rating | Pass |
| 9 | Rental and return | test_modes checks Borrowed, return request and two confirmations | Pass |
| 10 | Team collaboration | test_negotiation adds a member, verifies group chat and removes access | Pass |
| 11 | Report and resolution | test_community checks admin resolution and hiding | Pass |
| 12 | Unauthorized access | test_boundaries, test_order, test_negotiation and upload tests exercise denials | Pass for tested cases |
| 13 | Persistence | test_order logs out and back in to recover saved and completed records. Profile survives reload | Pass |
| 14 | Physical phone and desktop synchronization | Chromium mobile emulation and desktop contexts exchange messages and tasks. Physical pair unavailable | Pending |

**13 of 14 workflows verified locally (92.9%).** This measures the listed transitions only. It does not measure full feature scope, design quality or production readiness.

## Reproduce

Install requirements-dev.txt and Playwright Chromium or set CHROME to the browser executable. Run the following from the repository root.

```sh
python -m unittest discover -s tests -v
python tests/browser.py
python tests/exchange_browser.py
```

The backend suite passed 13 tests. Starlette emitted a TestClient deprecation warning about httpx. Track compatibility before upgrading. The browser scripts generate screenshots in build/ including landing.png, dashboard.png, dashboard-dark.png, mobile.png, shop.png, negotiation.png, workspace.png and handoff.png. The exchange script also checks worker control, empty Cache Storage, offline root navigation and successful reconnection.

A passing test covers only the asserted cases. Physical devices, Safari, Firefox, hosted CI, load testing, live providers, payment settlement and public deployment are outside this evidence.

Both browser scripts passed locally. The offline test reached the reconnect page without account text and returned to the signed-in dashboard after reconnection.

## V2 · 28 December 2026

24 backend tests passed. Three Chromium suites passed locally. The exchange
flow published a store, visited it from a phone viewport, opened the product,
agreed pickup, confirmed both sides, then verified the review from the store
URL. Auction testing includes simultaneous bids, deadline settlement and
duplicate sweeps. See [acceptance gates](ACCEPTANCE_TESTS.md) for scoring.

### Booking checks
The backend suite now has 28 passing tests. test_rental_calendar races approvals
and checks adjacent bookings, blocked dates, price totals and expiry.
test_return_case checks access before, during and after a dispute.
test_service_packages checks four tiers, invalid prices, immutable snapshots
and duplicate demo checkouts. The Chromium flow books a three-hour rental at
INR 225, submits a return photo and opens a case. A separate Premium booking
includes INR 100 of extras and records INR 850 in a simulated checkout.

### Deal Room
30 backend tests passed. Two contributors raced to finalize an exclusive
project after the creator approved both proposals. One workspace was created.
A Chromium client closed its WebSocket while holding a draft. Its peer sent a
message before reconnect. Both the draft and missed message appeared after
reconnection. Comparison and preview passed from 320 to 1440 pixels.

## Motion diagnostic
Chromium at 1440 × 900 on an empty signed-in Market page, with 3 warm-up frames and 30 timed synchronous renders including layout. Median 6.8 ms before the changes and 6.2 ms after (tests/motion_browser.py). These single runs exclude network and asynchronous paint and cannot establish a speed improvement.
