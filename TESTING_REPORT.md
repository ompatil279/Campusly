## Purchase planning

Chromium checked 320, 390 and 1280 px widths. From ₹8,700 in sales, fitting a ₹6,000 cap selected three totaling ₹5,500. Three shares totaled exactly ₹5,500. A saved Wanted listing was excluded. Closing reset the form. All five bookmarks remained saved with zero deals created. Zero budget, zero people and empty saved state covered.

[Mobile planner](docs/v3/budget.webp)

## Marketplace comparison

53 Python tests and the Node order inbox checks passed. Chromium marketplace and activity checks passed. Four synthetic listings verify the three-item limit, ₹1,100 price spread, recomputation after removal, mixed categories and clearing. Dialog widths checked from 320 to 1360 px.

[Desktop comparison](docs/v3/compare.webp)

## Skill demand

Node checks and all six Chromium suites passed, including discovery at 320, 390, 768 and 1400 px. Checks cover a deadline selection, whole labels, duplicates, special characters, selecting Python and restoring results. Physical devices and hosted deployment remain untested.

[Desktop](docs/v3/skill-demand-1400.webp) · [Mobile](docs/v3/skill-demand-390.webp)

## Skill coverage

53 Python tests and the Node project checks passed. Chromium discovery used six synthetic projects, verified full, partial and zero matches, and checked widths from 320 to 1400 px.

## Project chat shortcuts

All five Chromium suites and the Node project filter checks passed. On the 390 px applicant screen a message from the owner showed as one unread. The shortcut requested the expected room and showed that message. The Node check excludes other applicants’ room IDs. Physical devices untested.

[Applicant card](docs/v3/project-chat.png)

## Project contact filters

53 Python tests, Node project filters and Chromium activity passed. Includes archived rooms, unrelated applicants, own listings, saved projects, proposal counts and mobile switching.

## Calendar reminders

51 Python tests and Chromium activity and exchange flows passed. An independent check using icalendar 7.3.3 parsed four files downloaded in Chromium. The default had no alarm and each other file had one display alarm with the chosen lead time. The parser was used only for testing. Physical device alerts remain untested.

[Mobile reminder picker](docs/v3/pickup-reminder.png)

## Pickup calendar

51 Python tests and all five Chromium suites passed. The 360 px test saved the event and verified the place and time. Server checks cover stale versions, participant restrictions, UTF-8 folding, escaped text, no-store and omission of private notes and handover codes. No physical calendar app was tested.

[390 px schedule with synthetic meetings](docs/v3/pickup-schedule.png)

## Pickup schedule

50 Python tests passed. Chromium activity passed at 390 px after checking unread status before opening the proposal. The schedule fits the dialog and opens the correct order. Project filter checks also passed.

## O5 delayed refresh

With the state request held open, Create failed to open within the two-second check on aaec134. After the fix it opened before the response was released. Chromium activity and exchange both passed concurrently. No payload changes.

## V3 order browser

Chromium browser, design, motion, activity and exchange passed. Activity checks compact data, pickup version and messages after searching 21 orders. Corrected a selector to include the chat row. Exchange initially timed out opening Create under concurrent load, then passed alone. Investigate dismissal timing separately.

## V3 order API

49 Python tests passed after correcting the buyer and seller fixture selection. Chromium activity passed. The pickup regression checks access denial, code expiry, summary size, order and chat parity.

## V3 browser verification

49 Python tests passed on 9a45055. Chromium browser, exchange, design, motion and activity suites passed. The extended activity test also passed after the badge edit. Three isolated accounts create an agreement, publish a role, apply and close it. The applicant sees one Closed badge without reloading, with no horizontal overflow at 360 px.

[Applied](docs/v3/applied.png) · [Closed](docs/v3/closed.png)

## V3 R2 and R3

The 100-role regression checks a single SQL statement, stable order, matched pitches, empty roles, both block directions, suspension, applicant status and no raw pitch field for nonowners. See PERFORMANCE_BASELINE.md for timing.

## V3 R1

Both role tests passed, covering owner authorization, committed status at notification time, retry behavior and rejected late applications. Read path unchanged at 101 statements.

## V3 baseline

45f3413 on Python 3.12.16 passed 47 unit tests and Chromium activity checks with synthetic records. See PERFORMANCE_BASELINE.md.

# Campusly V2 release rehearsal · 28 December 2026

**95/100 on the [sampled gates](ACCEPTANCE_TESTS.md).** Physical phone testing is outstanding. The [current matrix](FEATURE_MATRIX.md) tracks features outside the sample. All records and screenshots in the rehearsal were synthetic.

| Check | Observed result |
|---|---|
| Python 3.12.16 in a fresh virtual environment | Both requirements files installed, pip check passed, 46 tests passed with no failures. Starlette emitted a TestClient deprecation warning. |
| Chromium 158 | Project, exchange, design, activity and reduced-motion browser suites passed. All web scripts passed node --check. |
| Firefox 153 and WebKit 26.5 | The two-account activity flow passed separately on both engines. It checked private requests, saved search delivery, date filtering, offline drafts and width limits. |
| Layout | 320, 360, 390, 430, 768, 1024, 1440 and 1920 CSS pixels in design and activity checks. The checks cover selected screens. |
| Upgrade and recovery | Previous main 4e4fb8a created an account and listing. Two V2 process starts preserved them. A restore to a new file passed integrity checks and the previous revision could log in and read the listing. A deliberately interrupted migration rolled back in test_upgrade_and_recovery. |
| External verification | No physical phones, hosted release, external payment, live AI, independent accessibility or production load validation. WebKit on Linux is not evidence for iOS devices. |

Browser setup used CHROME pointing at an installed Chromium executable after the Playwright Chromium download returned HTTP 403. Firefox and WebKit were installed through Playwright. WebKit required local GTK, Graphene, Cairo and LZO libraries. The final test runs passed. [Landing](docs/v2/hero.png) · [Mobile](docs/v2/mobile.png) · [Agreement](docs/v2/deal-room.png) · [Insights](docs/v2/insights.png)

## Reproduce V2 locally

Use a clean Python 3.12 virtual environment and a trusted checkout of the previous revision. Run from the repository root. Set CHROME if using a separately installed Chromium. Run one copy of each script at a time on free loopback ports 8342–8347.

```sh
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip check
python -m playwright install chromium firefox webkit
mkdir -p build/previous
git archive 4e4fb8a | tar -xf - -C build/previous
BASE_SCHEMA=build/previous/001.sql python -m unittest discover -s tests -v
python tests/browser.py
python tests/exchange_browser.py
python tests/design_browser.py
python tests/motion_browser.py
python tests/activity_browser.py
BROWSER=firefox python tests/activity_browser.py
BROWSER=webkit python tests/activity_browser.py
python tests/release_smoke.py build/previous
```

The historical results below use different denominators. The current sample counts each gate once.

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

## Order refresh · 30 December 2026

With 100 synthetic reserved orders and 50 scheduled pickups, the marketplace part of /state executed 109 SQLite statements at 0ce36c1 and 9 with the join. The returned data matched in 60 alternating paired runs after two warm-ups. Local median elapsed time fell from 2.434 ms to 2.153 ms. This excludes HTTP, rendering and other state sections. test_pickup_query_count checks constant statement count, mixed stages, missing pickups, expiration and access. All 47 backend checks and the Chromium exchange flow passed.

## Order history · 30 December 2026

The Chromium activity test created 21 synthetic offers, checked the 20-card boundary, loaded the last result, filtered unread orders and opened a pickup by location. Member and item search, clearing and empty results passed. The exchange flow passed after scoping the completion assertion to the active order dialog. [Phone layout](docs/v2/orders.png). Filtering is local and does not reduce network payloads.

Phase 17 passed 53 Python tests, market and activity browser checks and Node order and project checks. Four synthetic sales gave ₹2,450 overall and ₹2,800 for cameras. See [preview](docs/v3/market-price.webp).

Phase 18 passed 53 Python tests, Node prices, order inbox and project filters, and seven Chromium suites (browser, exchange, activity, design, motion, discovery, market). Checked ₹1,100 and ₹400 differences, exclusions, return navigation and retention of a full shortlist. [Synthetic example](docs/v3/lower.webp).
