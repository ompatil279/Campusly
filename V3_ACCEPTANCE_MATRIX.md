# V3 recruitment milestone

Verified score starts at 0/100. Count only passing criteria on a confirmed remote tree.
This is a scoped milestone, independent of the V2 product score.

| ID | Weight | Evidence required | Status |
|---|---:|---|---|
| R1 | 25 | Closing a role triggers sync after commit and excludes late applications | VERIFIED |
| R2 | 25 | 100 openings with matching pitches in one SQL statement | VERIFIED |
| R3 | 10 | Hide pitches from nonowners and filter suspended or blocked applicants | VERIFIED |
| R4 | 20 | Connected narrow browser updates without a manual reload | VERIFIED |
| R5 | 15 | Full unit suite and five Chromium suites pass on revised application | VERIFIED |
| R6 | 5 | Record measurements, revisions and deployment notes | VERIFIED |

R1 through R6 verified against the fetched changes through eeb7394 and the linked
[testing report](TESTING_REPORT.md), [performance results](PERFORMANCE_BASELINE.md)
and [revision log](DEVELOPMENT_STATUS.md). Recruitment milestone total 100/100.
No score has been assigned to the broader V3 backlog.

## Order loading milestone

| ID | Weight | Evidence required | Status |
|---|---:|---|---|
| O1 | 35 | Summary under half the full order bytes with stable IDs and fields | VERIFIED |
| O2 | 25 | Detail access restricted to participants and current buyer code | VERIFIED |
| O3 | 25 | Client loads summary and opens selected detail with chat | VERIFIED |
| O4 | 15 | Browser regression including filters and pickup place | VERIFIED |

Order loading verified through aaec134, 100/100 for O1–O4. Server pagination remains open.

Additional regression O5 (unweighted) · TESTED · Withhold the order refresh response,
open Create, release the response and check that the service form still opens.

## Pickup coordination milestone

| ID | Weight | Evidence | Status |
|---|---:|---|---|
| P1 | 30 | Ordered schedule, participant visibility, blocked and failed exclusions | VERIFIED |
| P2 | 20 | Phone layout and navigation to the proposal | VERIFIED |
| P3 | 30 | Confirmed current version only, private calendar data | VERIFIED |
| P4 | 20 | Download and verify event on phone viewport | VERIFIED |

P5 · Optional calendar reminder extension · TESTED. Default off, 15, 30 and 60 minutes checked in downloaded files. No additional weight in the original P1–P4 score.

## Project follow-up

| ID | Weight | Evidence | Status |
|---|---:|---|---|
| F1 | 30 | Personal contact filters combine with saved and proposal filters | VERIFIED |
| F2 | 20 | Switch filters on a narrow screen and keep the correct count | VERIFIED |
| F3 | 25 | Show only the current applicant's conversation and unread status | TESTED |
| F4 | 25 | Open the correct conversation from the mobile card | TESTED |

## Skills and discovery

| ID | Weight | Evidence | Status |
|---|---:|---|---|
| D1 | 25 | Deduplicate skills, distinguish whole labels and rank by coverage | VERIFIED |
| D2 | 20 | Display coverage at 320, 390, 768 and 1400 px without overflow | VERIFIED |
| D3 | 30 | Count matching projects per skill within the current results | TESTED |
| D4 | 25 | Select and clear a skill without dropping unrelated filters | TESTED |

## Marketplace decisions

| ID | Weight | Evidence | Status |
|---|---:|---|---|
| M1 | 25 | Three-item selection, non-destructive limit, removal and clearing | VERIFIED |
| M2 | 25 | Same-category fixed sale differences, mixed-category exclusion, responsive dialog | VERIFIED |
| M3 | 25 | Selected saved item totals and remaining or excess budget | TESTED |
| M4 | 25 | Accurate shared costs and small-screen controls | TESTED |

## V3 price discovery milestone

| ID | Weight | Evidence | Status |
|---|---:|---|---|
| M5 | 25 | Active sale distribution and category medians | TESTED |
| M6 | 25 | Keyboard limit, reset and 320–1360 px layout | TESTED |
| M7 | 25 | Lower priced alternatives with exclusions | NOT STARTED |
| M8 | 25 | Pair preview preserves shortlist | NOT STARTED |
