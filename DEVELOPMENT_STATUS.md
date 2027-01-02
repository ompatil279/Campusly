# Campusly 4.0 · [Draft PR 15](https://github.com/ompatil279/Campusly/pull/15)

V4 uses `feat/campusly-v4-platform` from main `4086a39`. Keep the pull request in draft until authorized. [Screenshots, upgrade steps and performance evidence](docs/v4/README.md).

| Feature and GitHub commit | Frontend | Backend | Database | Integration | Evidence and remaining work |
|---|---|---|---|---|---|
| Mixed group orders and handoff · [89a07e1](https://github.com/ompatil279/Campusly/commit/89a07e17753264ce7158c1aec974771f3c3cc2c3) | NOT STARTED at this commit | VERIFIED | VERIFIED · 004 | TESTED | Concurrent submissions, stale approval, capacity, visibility, role checks and migration of old orders passed. UI in next commit. |
| Variant editor, live estimates and packing view · [5a6d027](https://github.com/ompatil279/Campusly/commit/5a6d027eea8d4dd70f5229b441e976f5f185d24e) | VERIFIED | VERIFIED | VERIFIED · 004 | TESTED | Separate buyer and organizer sessions, 320–1280 px layout, tier calculation, CSV, edits, packing and receipt passed. Open sheets require reopening for remote changes. |
| Team whiteboard · [c602aa9](https://github.com/ompatil279/Campusly/commit/c602aa93262f21b06c33e0ad8333ca3df88c1656) | VERIFIED | VERIFIED | VERIFIED · 005 | TESTED | Two clients, keyboard and pointer movement, drawing, undo, deletion, access and stale edits passed. Single worker only. Offline edits and physical devices untested. |

At c602aa9 the local suite passed 58 discovered unit tests, 3 separately discovered meeting tests, 8 Node suites and 9 Chromium workflows. The release rehearsal passed against 4086a39. All three commits were fetched and verified against the staged Git trees. No deployment or merge.

## Next substantial work · NOT STARTED

Collaborative shopping sessions across listings are distinct from the single-listing group buys above. Evaluate invitation and removal rules, live shortlist changes, private budget visibility, blocked users, changed prices and unavailable stock before implementation. Keep independent personal saved lists private.

# Marketplace decisions

M1–M2 · high priority · VERIFIED [f4ecc5f](https://github.com/ompatil279/Campusly/commit/f4ecc5f15f20ae30941a5a41e1ddbacf37a2cb75) · Responsive comparison and explicit selection limit. Existing listing data, no schema changes.

M3–M4 · medium priority · TESTED · Saved-item budget and shared cost calculator. Local browser only, no server writes. Phone widths and desktop tested. PR 8 records the final revision.

# Skills and discovery

D1–D2 · medium · VERIFIED [777fdce](https://github.com/ompatil279/Campusly/commit/777fdcef9c6db2ca706737ae69fdd66e87edc798) · Project skill rings, compact sorting, server unchanged. Node and Chromium layout tests.

D3–D4 · medium · TESTED · Toggle between weekly deadlines and skill demand. Both panels start collapsed on phones. Select a skill to filter the cards. Existing API, no database changes. See PR 6 for the revision.

# V3 project follow-up

F1–F2 · medium priority · VERIFIED [62ee0d8](https://github.com/ompatil279/Campusly/commit/62ee0d85a451110877a9e0cc601f14ae42801c7b) · Contact filters on Explore, using existing room data. Mobile and filter checks passed.

F3–F4 · medium priority · TESTED · Project cards link to the applicant’s existing room with status and unread count. Mobile Chromium and Node checks. No server or database changes. Revision tracked in PR 6.

# V3 pickup coordination

P1–P2 · high priority · VERIFIED [ebb0303](https://github.com/ompatil279/Campusly/commit/ebb03038c2421d8a40660c464927b953f70ba3e1) · Orders schedule and direct proposal review, using the existing SQLite data.

P3–P4 · medium priority · VERIFIED [6d53134](https://github.com/ompatil279/Campusly/commit/6d531340a49e10a52f5d458f453b4d1418eb9f46) · Calendar button on schedule and order views, version-checked server download, no migration. Mobile Chromium download passed. Calendar app imports remain untested. See PR 3 for the revision.

P5 · medium priority · TESTED · Optional reminders in mobile schedule and order downloads. Server validates lead time. No migration. See PR 3 for the revision. Device notification delivery remains untested.

# V3 order loading

O1 and O2 · high priority · VERIFIED [84ad802](https://github.com/ompatil279/Campusly/commit/84ad8021f89fcdfb239b1dbac4161243a112eefa) · Optional summaries and participant-only details. Existing SQLite schema. Browser uses the summary mode. See TESTING_REPORT.md.

O3 and O4 · high priority · VERIFIED [aaec134](https://github.com/ompatil279/Campusly/commit/aaec134f7e1afe52d39be24aa4c422a7babdc835) · Browser loads order details with messages. 390 px order search and pickup version passed. No database changes.

O5 · high priority · TESTED · Order dismissal refreshes in the background. No backend or schema changes. See the delayed response test in tests/activity_browser.py and the draft PR for the final revision.

# V3 recruitment milestone

Phase 00 VERIFIED [9c992a4](https://github.com/ompatil279/Campusly/commit/9c992a42d1756928d9188ee74255b010daa18abb).

R1 high priority · VERIFIED [70023b0](https://github.com/ompatil279/Campusly/commit/70023b04bdb933d93b6810021cacffd81f1abc74) · Server sends a refresh after closing pending applications. Existing views and schema retained. Two-client regression passed. Narrow viewport check passed.

R2 and R3 high priority · VERIFIED [9a45055](https://github.com/ompatil279/Campusly/commit/9a4505535cb74a034c1b8c47239ad7585af65fc9) · Owner-only SQL aggregation retains the existing browser response and schema. Query budget and access tests passed. Mobile Chromium passed.

R4 and R5 · medium priority · VERIFIED [eeb7394](https://github.com/ompatil279/Campusly/commit/eeb73948c1405cb928ee60d82e493d538907d58d) · 360 px applicant view shows a single closure label after a live refresh. No backend or schema change. See TESTING_REPORT.md. Physical devices remain untested.

R6 · documentation · Reviewed benchmarks, browser captures and deployment notes against eeb7394. The draft PR tracks the final evidence revision.

Baseline measured on 45f3413. See [roadmap](CAMPUSLY_V3_ROADMAP.md) and [acceptance](V3_ACCEPTANCE_MATRIX.md). V2 history follows.

# Campusly 2.0

[Roadmap](CAMPUSLY_V2_ROADMAP.md) · [Feature inventory](FEATURE_MATRIX.md) · [Scoring](ACCEPTANCE_TESTS.md)

Verified baseline **25/100** from B1, W1, W2, T1 and S1. All 13 backend checks and both browser flows passed locally on Python 3.12. Physical mobile testing remains open. Implementation and verification are tracked separately.

Current score **95/100**. D1 passed locally in release_smoke.py against 4e4fb8a. T3 remains open for physical phones. B5 passed using main schema 4e4fb8a in test_upgrade_and_recovery, including two fresh processes. W5 passed in test_search_alerts, test_weekly_visibility and activity_browser.py. B4 passed with test_club and Studio role checks. S2 passed in test_passport_visibility, test_private_college_filter, test_inbox_controls and test_copilot_consent. W3 passed for role matching, application and restricted Studio access. T2 passed in test_simultaneous_assignment and the Chromium socket recovery flow. B2 passed for rental conflicts and package pricing. F4 passed for responsive galleries and 320px demo checkout. W4 passed for storefront through pickup and review in exchange_browser.py. B3 passed in test_filtered_cursor, test_auction and test_reserve. F3 passed for command selection, page reload and browser history. F2 passed for three entry points, six categories and retained search after signup. F1 passed in tests/design_browser.py across eight widths, with a reload and a second tab.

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
| 07b | Deal Room | P0 | Discussion, price timeline, comparison and agreement preview | Existing version endpoints | Existing versions and approvals | Emulated | Chromium 320px to 1440px and two approvals | IMPLEMENTED | VERIFIED | [fc9a2ad](https://github.com/ompatil279/Campusly/commit/fc9a2addc714f26da9ab679a13d4d48a36117ebf) | Reconnect and race tests |
| 07c | Exclusive assignment and reconnect | P0 | Two real browser sessions | Concurrent approval test | Single workspace assertion | Emulated | 30 backend, socket reconnection and draft recovery | IMPLEMENTED | VERIFIED | [6446785](https://github.com/ompatil279/Campusly/commit/6446785e7615fc6564e99f870331fe695a0e2326) | Physical handover between networks |
| 08a | Studio task board | P0 | Milestones, priority, dependencies, drag and progress | Parent and prerequisite enforcement | task_plan | Emulated | 31 backend and Chromium drag plus mobile move | IMPLEMENTED | VERIFIED | [6e378e8](https://github.com/ompatil279/Campusly/commit/6e378e8046e87ed35bdb09030e971bee8ec00bcb) | Scheduling and notes |
| 08b | Shared Studio | P0 | Team notes, roles and meeting scheduler | Version checks and member permissions | studio_notes and meetings | Emulated | 32 backend, two-session meeting and notes | IMPLEMENTED | VERIFIED | [820eed8](https://github.com/ompatil279/Campusly/commit/820eed82504b87fd4ea936b3a0d9a5a70869d3d2) | Calendar and file history |
| 08c | Studio calendar and revisions | P0 | Monthly agenda and per-author download history | Existing private downloads and meetings | Files grouped by name and uploader | Emulated | Chromium task dates, meetings and two versions | IMPLEMENTED | VERIFIED | [28b6948](https://github.com/ompatil279/Campusly/commit/28b694815ac1bd17248c72ef450d78fb2e0c3a01) | Physical device checks |
| 09a | Project message reliability | P0 | In-memory drafts, retry and earlier messages | Acknowledged IDs and cursor reads | message_keys | Emulated | 33 backend and lost-response Chromium test | IMPLEMENTED | VERIFIED | [11c7d27](https://github.com/ompatil279/Campusly/commit/11c7d2709c05e646bd760f040acf6503ecd7330f) | Other chat types and folders |
| 09b | Member inbox | P0 | Requests, filters, stars, folders, alert and presence controls | Owner-scoped preferences | quiet_members, inbox_settings and starred_messages | Emulated | 34 backend and both browser flows | IMPLEMENTED | VERIFIED | [c16e319](https://github.com/ompatil279/Campusly/commit/c16e3195f170cb8af4f1f0b0d1fb6645dfa4332a) | Unread counts limited to project chats |
| 09c | Attachment previews | P0 | Text preview, voice controls and photo gallery | Existing protected downloads | No change | Emulated | 4 upload tests plus Chromium gallery | IMPLEMENTED | VERIFIED | [0614b02](https://github.com/ompatil279/Campusly/commit/0614b02310afd9b03af7931995f6e35a5c4c96a8) | PDF download only and device audio |
| 09d | Team and order delivery | P0 | Retry, unread filtering and history | Acknowledgement and per-member reads | channel_keys and channel_reads | Emulated | 34 backend and both browser flows | IMPLEMENTED | VERIFIED | [fae1f77](https://github.com/ompatil279/Campusly/commit/fae1f77046283b6ba0acb9463ffa4391763c4ca3) | Stars and folders remain project-only |
| 10a | Campusly Passport | P0 | Visibility, section order, records, sharing and PDF | Filtered projections, badges, JSON and visits | passports | Emulated | 36 backend plus project and marketplace browsers | IMPLEMENTED | VERIFIED | [74a385e](https://github.com/ompatil279/Campusly/commit/74a385ec33794c7686239f3999ceec48cb3ec8f4) | College attestation and multilingual PDF |
| 11a | Role recruitment | P0 | Skills, schedules, roles and decisions | Capacity checks and membership grants | openings and applicants | Emulated | 37 backend and three-account matching to Studio | IMPLEMENTED | VERIFIED | [dee1766](https://github.com/ompatil279/Campusly/commit/dee176697ed9cdd5c5ba061821de1aeab372962b) | Schedule inferred from preferences |
| 12a | Copilot | P0 | Local suggestions and explicit opt-in provider drafts | Consent enforcement and resized photo input | No provider output stored | Emulated | 38 backend, mock provider and two Chromium flows | IMPLEMENTED | VERIFIED | [1decd92](https://github.com/ompatil279/Campusly/commit/1decd920fead69ad0fd53a5c98f4b89cceb240b3) | Live model, vision and translation quality |
| 13a | Campus Radar | P0 | Feed filters, polls, event registration and calendar | Private roster and aggregated votes | poll_votes, registrations | Emulated | 39 backend and exchange Chromium | IMPLEMENTED | VERIFIED | [8fd19a8](https://github.com/ompatil279/Campusly/commit/8fd19a8228f0fce144b7889d57ccaad50531eeba) | Clubs and approved zones |
| 13b | Club administration | P0 | Profiles, committee, announcements, events, volunteers, member links | Moderator approval and owner permissions | clubs, club_members, club_posts | Emulated | 40 backend and exchange Chromium | IMPLEMENTED | VERIFIED | [dc34a0e](https://github.com/ompatil279/Campusly/commit/dc34a0ea56417b05e25c5da56c849512c78e9035) | Public zone map, document host permissions |
| 14a | Group orders | P0 | Choices, tiers, organizer summary and Excel-compatible CSV | Atomic tier selection and finalization | group_batches, group_choices | Emulated | 41 backend plus Chromium exchange | IMPLEMENTED | VERIFIED | [fcdab39](https://github.com/ompatil279/Campusly/commit/fcdab39491dd19e2e19d205c09a52734e86f224c) | One customization per member |
| 14b | Pickup coordination | P0 | Meeting proposals, reports and 10-minute codes | Version checks and single use code | pickups, reports | Emulated | 42 backend and two-party Chromium | IMPLEMENTED | VERIFIED | [d16aff2](https://github.com/ompatil279/Campusly/commit/d16aff2c88512310d96eb9390f8608d2898ae975) | Campus time zone configuration |
| 14c | Private requests and matching | P0 | Rental-only or buy requests, hidden names, lost and found | Author-only keyword and budget matches, moderator access | Listing details | Emulated | 43 backend and activity Chromium | IMPLEMENTED | VERIFIED | [a511b3a](https://github.com/ompatil279/Campusly/commit/a511b3abfcc3c716375161a16a3e03a7d8ed1dda) | Keywords limited to 500 candidates, no anonymity guarantee |
| 15 | Activity centre | P0 | Grouped notifications with actionable digests | Durable scheduled saved searches | alert_settings, search_hits | Emulated | 44 backend plus weekly visibility and activity Chromium | IMPLEMENTED | VERIFIED | [e2f322a](https://github.com/ompatil279/Campusly/commit/e2f322adec81bf3d218845456b3b8b4164aab62c) | External push, broader quiet preferences and explicit categories |
| 16 | My insights | P0 | Trends, calendar, category bars, date filters and CSV | Private order and agreement rollups | Read only | Emulated | 45 backend, activity Chromium | IMPLEMENTED | VERIFIED | [e0faba6](https://github.com/ompatil279/Campusly/commit/e0faba65de4ce3579e96842f6c2166fe54c0b039) | No verified financial settlement, UTC offer cohorts |
| 17 | Mobile forms and offline handling | P0 | Keyboard-aware dialogs, reconnect banner, standalone refresh | N/A | N/A | Emulated | Design and activity Chromium at eight widths | IMPLEMENTED | VERIFIED | [5085a3c](https://github.com/ompatil279/Campusly/commit/5085a3c9f07fa51f535331ca88e0bca9ec408109) | Physical Android and iOS, installed standalone gesture |
| 18 | Motion and photo inspection | P0 | 2× pan, active navigation, saved feedback, panel transitions | N/A | N/A | Emulated | Exchange and motion Chromium | IMPLEMENTED | VERIFIED | [05722b5](https://github.com/ompatil279/Campusly/commit/05722b51cec16b46e0c9edd66df2b01e08f394d3) | Device frame profiling, final zoom height regression |
| 19 | Versioned database upgrades | P0 | Existing screens unchanged | Atomic migration, verified restore, structured migration log | SQLite versions 1 and 2 | Emulated | 46 backend, recovery restart rerun and activity Chromium | IMPLEMENTED | VERIFIED | [bcbf82a](https://github.com/ompatil279/Campusly/commit/bcbf82ae49e50d96850f0f0a2db1f710de5f6fc4) | Production scaling and recovery drill |
| 20a | Release rehearsal | P0 | Activity on Chromium, Firefox and WebKit | Local Uvicorn and previous revision | Isolated upgrade and rollback | Emulated | 46 backend, five Chromium suites, Firefox and WebKit activity, rollback | IMPLEMENTED | VERIFIED | [097d6af](https://github.com/ompatil279/Campusly/commit/097d6af0bc8abd413423254ec18265ab768bfffd) | Physical devices, hosted checks |
| 21 | Pickup query efficiency | P1 | Existing order UI | Joined pickups with buyer-only codes | No migration | Chromium emulation | 47 backend, exchange browser | IMPLEMENTED | VERIFIED | [4a3c9d1](https://github.com/ompatil279/Campusly/commit/4a3c9d105926e4bbfa1157485c4222a079b17d1f) | Hosted timing |
| 22 | Order history | Search, status filters and 20-card batches | Existing authorized state | No migration | 320 and 390 px | Chromium activity and exchange | IMPLEMENTED | VERIFIED | [8fdffa2](https://github.com/ompatil279/Campusly/commit/8fdffa27e4448623940f6f53db9293d33b8b9d31) | Full history still transferred |

## Release checkpoint

[Draft PR #3](https://github.com/ompatil279/Campusly/pull/3) contains the development branch. Step 00 used the main baseline listed above. [Initial audit](https://github.com/ompatil279/Campusly/commit/f99a1a74ad3d314d74499c1d30f386a93a15e99c) established the sample. The source links identify implementation commits. Earlier remaining-work notes describe each checkpoint. See the [current feature matrix](FEATURE_MATRIX.md) for outstanding scope.

The sample awards 20/20 frontend, 25/25 backend, 25/25 workflows, 10/15 reliability, 10/10 security and privacy checks, and 5/5 local release documentation and rehearsal. It excludes production sign-off, independent security assessment and full roadmap coverage. T3 is BLOCKED pending physical device access. Test the installed app on Android and iOS, including virtual keyboards, touch targets, gallery swipes, reconnects and private offline behavior.

## Original inspection findings

Local and remote main had identical trees despite different commit IDs. No local edits or open V2 PR. No failures in exercised journeys. The main bottleneck is the broad /state response, including all member profiles and presence. Private visibility controls, paged reads and migration history remain open. Theme definitions are duplicated. Universal search has an icon-only name. Mobile behavior lacks physical validation. CI covers upload regressions only.

## Historical record · 27 December 2026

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

## Phase 17 · M5–M6 · P1 · VERIFIED
Marketplace price explorer, responsive histogram and spending limit. Client only, existing data, no migration. See tests/market_browser.py. Next, verify alternatives and pair preview.

[Phase 17 commit](https://github.com/ompatil279/Campusly/commit/42794831a7c922dd2cc511154a71534395dd18d9) verified upstream.

## Phase 18 · M7–M8 · P1 · TESTED
Responsive listing alternatives and pair previews reuse client data. No backend or database changes. Browser and Node coverage in tests/market_browser.py and tests/prices.cjs. Physical devices and hosted checks remain open. See PR #8 for remote commit evidence.
