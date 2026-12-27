# Campusly 2.0

[Roadmap](CAMPUSLY_V2_ROADMAP.md) · [Feature inventory](FEATURE_MATRIX.md) · [Scoring](ACCEPTANCE_TESTS.md)

Verified baseline **25/100** from B1, W1, W2, T1 and S1. All 13 backend checks and both browser flows passed locally on Python 3.12. Physical mobile testing remains open. Implementation and verification are tracked separately.

Current score **60/100**. B2 passed for rental conflicts and package pricing. F4 passed for responsive galleries and 320px demo checkout. W4 passed for storefront through pickup and review in exchange_browser.py. B3 passed in test_filtered_cursor, test_auction and test_reserve. F3 passed for command selection, page reload and browser history. F2 passed for three entry points, six categories and retained search after signup. F1 passed in tests/design_browser.py across eight widths, with a reload and a second tab.

| ID | Feature | Priority | Frontend | Backend | Database | Mobile | Coverage | Implementation | Evidence | Source | Remaining |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 00 | Baseline | P0 | Reviewed | Reviewed | SQLite | Emulated | 13 tests, 2 flows | IMPLEMENTED | VERIFIED | [4e4fb8a](https://github.com/ompatil279/Campusly/commit/4e4fb8a230439b12ebb0f3fd298412700e4c79da) | Device testing |
| 01a | Shared tokens | P0 | CSS palette and scale | N/A | N/A | 320 to 1920 | design_browser | IMPLEMENTED | VERIFIED | [fc20c37](https://github.com/ompatil279/Campusly/commit/fc20c373fb63af45b2cd84ea149acf550f368786) | Check authenticated pages |
| 01b | Shared dialogs | P0 | Keyboard confirmation and icon labels | N/A | N/A | Emulated | design_browser and user flows | IMPLEMENTED | VERIFIED | [6e5d960](https://github.com/ompatil279/Campusly/commit/6e5d96000b94aad03ed397de740703aba94a10d8) | Other native prompts |
| 01c | Appearance preferences | P0 | OS default, tab sync and density | N/A | N/A | Emulated | design_browser | IMPLEMENTED | VERIFIED | [6a530eb](https://github.com/ompatil279/Campusly/commit/6a530ebf7d4491ea6cc51a714b664cad03c6c446) | Device verification |
| 01d | Mobile spacing and keyboard access | P0 | Skip link, mobile theme and touch sizing | N/A | N/A | Emulated | design_browser | IMPLEMENTED | VERIFIED | [243b1c2](https://github.com/ompatil279/Campusly/commit/243b1c2fc49c21982de0c2a080dba3eaeb6f0e26) | Screen reader audit |
| 02a | Hero and selling entry | P0 | Registration routes and original WebP | N/A | N/A | Emulated | Three signup paths | IMPLEMENTED | VERIFIED | [bbb96de](https://github.com/ompatil279/Campusly/commit/bbb96de02618eb926ef8661904caa50fe9336c3a) | OAuth return path |
| 02b | Category discovery | P0 | Topic menus and search suggestions | N/A | N/A | Emulated | 6 menus and 4 signup paths | IMPLEMENTED | VERIFIED | [99b8436](https://github.com/ompatil279/Campusly/commit/99b84362fd5ccfa0f948dc792b7bc2277bd7db3c) | Search refinement |
| 02c | Public discovery | P0 | Opt-in title cards, safety and CTA | Owner consent and bounded public feed | previews table | Emulated | 14 backend tests and 3 Chromium suites | IMPLEMENTED | VERIFIED | [efc14e2](https://github.com/ompatil279/Campusly/commit/efc14e25267598dd37996f76daa244742ded46a9) | Storefront previews after Step 05 |
| 02d | Hero performance | P0 | Responsive image and frame-limited tilt | N/A | N/A | Emulated | Small asset, pointer reset, reduced motion | IMPLEMENTED | VERIFIED | [f8d3415](https://github.com/ompatil279/Campusly/commit/f8d3415aa693654d231beac093aa9cba200697d8) | Field performance measurement |
| 03a | Member navigation | P0 | Sidebar, saved hub, global search and campus filter | N/A | N/A | Emulated | 3 browser suites | IMPLEMENTED | VERIFIED | [9635467](https://github.com/ompatil279/Campusly/commit/9635467283d7a8aea94dea961d44b62266b341a8) | Campus is self-reported |
| 03b | Universal Create menu | P0 | Grouped actions and mobile sheet | N/A | N/A | Emulated | 13 actions, sale and team forms | IMPLEMENTED | VERIFIED | [f8c3bfc](https://github.com/ompatil279/Campusly/commit/f8c3bfcba930d82b0cfd37a3921d36608695cbe1) | Physical gesture checks |
| 03c | Keyboard navigation and history | P0 | Ctrl+K, breadcrumbs and named page links | N/A | N/A | Emulated | Three Chromium suites including Back and Forward | IMPLEMENTED | VERIFIED | [7417c83](https://github.com/ompatil279/Campusly/commit/7417c838c52b682acc9e0f4419953f771a3ad044) | Gesture support |
| 03d | Recent pages and mobile navigation | P0 | Per-account browser history and swipe dismissal | N/A | N/A | Emulated | Project and trade flows | IMPLEMENTED | VERIFIED | [ab4c7b7](https://github.com/ompatil279/Campusly/commit/ab4c7b7da65c2b29ea123ec21ee7d0d0958157af) | Physical touch testing |
| 04a | Personal dashboard | P0 | Conditional account and campus modules | Existing state | Existing tables | Emulated | Project and marketplace browsers | IMPLEMENTED | VERIFIED | [87ff163](https://github.com/ompatil279/Campusly/commit/87ff163aee2fbd0f85cc866884e16112d18c624e) | Ordering and pins |
| 04b | Dashboard preference storage | P0 | Controls pending | Validated partial updates | campus_preferences | Emulated | 15 backend tests including isolation and invalid inputs | IMPLEMENTED | VERIFIED | [f9bd18a](https://github.com/ompatil279/Campusly/commit/f9bd18a908f6d642339f611e2db7e02c1e3ff6de) | Editor |
| 04c | Dashboard customization | P0 | Drag, keyboard move, pin, hide and reset | Layout endpoint | Per-user settings | Emulated | Browser drag, Enter, save, reload and restore | IMPLEMENTED | VERIFIED | [2c71b5f](https://github.com/ompatil279/Campusly/commit/2c71b5ffcd22232e3b80ceb4ac0dcee069afa06a) | Device confirmation |
| 04d | Contextual recommendations | P0 | Shared interests and listing match reasons | Exclude blocked collaborators | Profiles and blocks | Emulated | 16 tests and two browser flows | IMPLEMENTED | VERIFIED | [92afae7](https://github.com/ompatil279/Campusly/commit/92afae725bbcbd0b8cfa472a589543d3ee4b773d) | No semantic matching |
| 05a | Product previews and gallery | P0 | Quick look, swipe and keyboard viewing | Existing authorized photos | pictures | Emulated | 2 uploads, 4 widths, offer and handoff | IMPLEMENTED | VERIFIED | [364fd69](https://github.com/ompatil279/Campusly/commit/364fd693690d88f877fd34f6e70e872b581a387c) | Physical swipe and checkout checks |
| 05b | Paginated product search | P0 | Criteria editor, next and previous | Search API | Parameterized keyset paging | Emulated | 17 tests and mobile marketplace | IMPLEMENTED | VERIFIED | [a958db7](https://github.com/ompatil279/Campusly/commit/a958db7262b2a9f775bf59da538fd77d5f00060e) | Snapshot still loads inventory |
| 05c | Saved filter sets | P0 | Name, reapply and remove criteria | Owner-only save and delete | product_filters | Emulated | 18 tests and browser reload | IMPLEMENTED | VERIFIED | [ae1e29a](https://github.com/ompatil279/Campusly/commit/ae1e29a03dc2b5b2b1001a24e232aea5cbbdd10c) | Scheduled alerts later |
| 05d | Price tracking | P0 | Price chart and one-time target controls | Atomic threshold alerts | price_targets and prices | Emulated | 19 tests and mobile alert set and removal | IMPLEMENTED | VERIFIED | [13e45ca](https://github.com/ompatil279/Campusly/commit/13e45ca5a2818c0ded5fb4b8f2596615cf07b45e) | Push alerts later |
| 05e | Discounted bundles | P0 | Itemized savings, shared reservation | Validate prices and edits | Listing details | Emulated | 20 backend and mobile handoff | IMPLEMENTED | VERIFIED | [6d1d47f](https://github.com/ompatil279/Campusly/commit/6d1d47f03676dff02b36f9d7539af554d88a7b26) | Separately listed stock stays independent |
| 05f | Timed discounts | P0 | Price, expiry and quote awareness | Server time and stale quote checks | flash_deals | Emulated | 21 tests and browser sale | IMPLEMENTED | VERIFIED | [22b8c03](https://github.com/ompatil279/Campusly/commit/22b8c03ccdaff43867f7863d1650d7ae5e5c7dd2) | Open tabs refresh on next sync |
| 05g | Auction lifecycle | P0 | Create, bid, history and confirmation | Atomic competition and timed settlement | auctions and bids | Emulated | 23 backend and Chromium flow | IMPLEMENTED | VERIFIED | [9a3ee16](https://github.com/ompatil279/Campusly/commit/9a3ee16e002009efc7a31bbe84f0d46b6c1c7944) | Cross-browser timing |
| 05h | Member storefronts | P0 | Branding, collections, reviews and QR | Member access and owner analytics | stores and store_images | Emulated | 24 backend and 3 Chromium suites | IMPLEMENTED | VERIFIED | [51bd666](https://github.com/ompatil279/Campusly/commit/51bd666aa6afc97424156b69cca49f14746dbda9) | Collections automatic by category |
| 05i | Product discovery | P0 | Swipe and arrow controls, reply estimates | Average first reply after three conversations | Read-only aggregation | Emulated | 25 backend and browser gestures | IMPLEMENTED | VERIFIED | [c71b3c8](https://github.com/ompatil279/Campusly/commit/c71b3c8e35e91a6da4fd160b013f0d7b76ac8ea7) | Physical phone swipe |
| 06a | Rental availability | P0 | Date and hour pickers, blackout and totals | Serialized overlap checks and expiry | rental_terms and rental_blocks | Emulated | 26 backend and Chromium booking | IMPLEMENTED | VERIFIED | [e9e594c](https://github.com/ompatil279/Campusly/commit/e9e594ca781a2ccad5161dcac981284c2ff363c9) | Return evidence and reminders |
| 06b | Rental returns | P0 | Condition images and moderation case | Private evidence and due reminders | return_proof, rental_cases, return_reminders | Emulated | 27 backend, exchange and project Chromium | IMPLEMENTED | VERIFIED | [a9fe192](https://github.com/ompatil279/Campusly/commit/a9fe192d4e15186e2126d4f90c263819e4932776) | Retention policy before production |
| 06c | Service tiers | P0 | Basic, Standard, Premium, Custom and extras | Server total and demo checkout | service_orders | Emulated | 28 backend, mobile checkout and design suite | IMPLEMENTED | VERIFIED | [cb23ed1](https://github.com/ompatil279/Campusly/commit/cb23ed1b811ae170e69c118a3cbe7cc68fde0d95) | One extra per tier |
| 07a | Proposal expiry and personal notes | P0 | Validity editor, deadline and member notes | Locked expiry check and author-only read | offer_limits and negotiation_notes | Emulated | 29 backend and two-party Chromium | IMPLEMENTED | VERIFIED | [e9658d4](https://github.com/ompatil279/Campusly/commit/e9658d4c3ab0bf847008b9f74d9ef41b2e11bed5) | Comparison and timeline |
| 07b | Deal Room | P0 | Discussion, price timeline, comparison and agreement preview | Existing version endpoints | Existing versions and approvals | Emulated | Chromium 320px to 1440px and two approvals | IMPLEMENTED | TESTED | Current change | Reconnect and race tests |

## Findings

Local and remote main had identical trees despite different commit IDs. No local edits or open V2 PR. No failures in exercised journeys. The main bottleneck is the broad /state response, including all member profiles and presence. Private visibility controls, paged reads and migration history remain open. Theme definitions are duplicated. Universal search has an icon-only name. Mobile behavior lacks physical validation. CI covers upload regressions only.

# Campusly · 27 December 2026

See the [acceptance report](TESTING_REPORT.md) for measured coverage. Each row below describes available behavior and the remaining scope. Existing project features are identified separately from new work.

| Phase | User interface | Server and storage | Evidence and next work |
| --- | --- | --- | --- |
| 01 | Original flows inventoried | SQLite, integrations and deployment reviewed | [Baseline](PROJECT_AUDIT.md), ten tests passed |
| 02–03 | New landing page, illustration, search, responsive auth, light and dark themes | Existing sessions and registration. Member data stays behind login | Chromium checks. Accessibility audit and provider login still needed |
| 04 | Dashboard sections and navigation | Saved preferences, history and events | Browser and settings tests. No drag-and-drop layout |
| 05 | Listing forms, filters, comparison, favorites, photo viewer and offers | Listings, pictures, prices, deal state, private messages | Sale in Chromium. API photo and competing offer checks. Needs pagination |
| 06, 08–09 | Existing proposal comparison, signatures, task list and delivery. Added trade conversations | Versioned rooms, team records, attachments, deal chat and live updates | Project and trade flows tested. Rich collaborative editing and distributed live transport pending |
| 07, 15 | Service, wanted, rental, exchange and skill swap forms | Shared offer engine, date checks, return confirmations and ratings | API lifecycle tests. Service tier amounts are descriptive. Calendar availability and tier checkout pending |
| 10 | Profile fields, completeness and printing | Existing member profile JSON and new follows | Browser profile round trip. Fine-grained visibility and data export pending |
| 11 | Search suggestions, saved queries and skill matches | Client-side ranking of authenticated data, persisted preferences | Search storage tested. No semantic, visual or voice search |
| 12 | Existing opt-in assistant | Optional endpoint and model configuration | Missing-provider test only. No live model validation |
| 13–14, 16 | Opportunities, people, posts, comments, group buys and lost or found posts | Interests, moderation flags, quantity limits and replies | API tests cover selected paths. No advanced team matching, club administration or pooled checkout |
| 17 | Demo ledger and campus handoff history | Existing simulated payments and test adapter, separate deal confirmations | Simulated tests. No money moves, escrow or payout |
| 18 | Recent activity and dashboard counts | In-app events, price updates and view history | Price alert tested. Push delivery and scheduled digests pending |
| 19 | Admin controls and reports | Role checks, visibility restrictions, audit records | API and upload regression tests. Independent security review pending |
| 20 | Responsive pages, web manifest and reconnect screen | No private offline storage | Emulated Chromium only. Physical device and installation testing pending |
| 21 | Local screenshots and workflow tests | Single-process FastAPI and SQLite | No hosted release, load benchmark, recovery rehearsal or production sign-off |

## Git history

- [Audit and criteria](https://github.com/ompatil279/Campusly/commit/be5f9266f2ae7630733c33548a2de9f1902dbe01)
- [Landing and authentication](https://github.com/ompatil279/Campusly/commit/5a5518c8b7108e3c0c4a6ca55371ef14f6a45f61)
- [Exchange API and schema](https://github.com/ompatil279/Campusly/commit/2a196b069abc1d943dcb7a473f716ea35a862bb1)
- [Marketplace screens and browser test](https://github.com/ompatil279/Campusly/commit/d584fbbe4a9991b3a3f9ae498671b3d1118f8fbc)
- [Offline recovery and profile validation](https://github.com/ompatil279/Campusly/commit/d608b88729d598eb295fa72ad5a5073cbdeb40d7)
