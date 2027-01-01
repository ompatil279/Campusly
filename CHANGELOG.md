## Marketplace decisions

- Select listings from cards, compare asking prices in a category and keep your choices when the shortlist is full.
- Plan a purchase from saved sales, fit the most items under a limit and split the total across up to 50 people.

## Project discovery

- Compare the share of listed skills matched by your profile. Choose Skill coverage to rank by fraction, or For you to rank by count.
- See the five most requested skills across your filtered projects. Select a bar to narrow results. Clear the skill to keep the other filters.

## Project follow-up

- Filter open briefs by Contacted or Not contacted. Archived conversations still count. Personal listings are excluded from Not contacted.
- Resume your project conversation from Explore and see its status and unread count.

## Pickup coordination

- Choose an optional reminder when saving a confirmed pickup to a calendar.
- View active pickup proposals and confirmed meetings in date order from Orders.
- Export agreed pickup times and locations as private calendar files. Re-download after rescheduling.

## Order loading

- Added optional compact order state and participant-only details alongside chat.
- Browser refreshes omit full order details. Opening an order loads details with chat and binds the displayed pickup version to the report form.
- Keep Create responsive while the order list refreshes after dismissal.

## V3 development

- Display a single Closed badge when both a role and the application close.
- Load applicant lists in the role query, restricted to the owner.
- Closing a role refreshes connected sessions. Repeated closes leave the state unchanged without another broadcast.
- Added a reproducible team recruitment benchmark and separate acceptance criteria.

# Changes

## 28 December 2026 · V2 draft

- Added saved appearance and dashboard layouts, landing categories and keyboard navigation.
- Added filtered paging, galleries, price targets, bundled sales and timed discounts.
- Added auctions with seller approval and member storefronts with branding, grouped inventory, QR links, reviews and owner analytics.
- Added calendar bookings, returns, private photo evidence, damage cases, priced service tiers and simulated service checkout.

- Added proposal limits, private negotiation notes, agreement comparison, Studio tasks, meetings, file revisions, inbox controls, retry handling and delivery indicators.
- Added member Passports, recruitment, local Copilot hints and opt-in provider drafts.
- Added Radar polls and events, club moderation, tiered group ordering, pickup codes, private matches, scheduled saved-search notifications and order analytics.
- Updated mobile forms, reconnect feedback and photo inspection. Added atomic database upgrades and a restore command. Read the [upgrade instructions](DEPLOYMENT_GUIDE.md) before startup.

## 27 December 2026 · Evaluation build

- Added a responsive white and blue homepage, search entry, account screens, dashboard sections and dark theme refinements.
- Added member listings, photos, saved searches, comparisons, price alerts, private offers and two-sided handoff confirmations. Added service reviews, rental returns, wanted posts and exchanges.
- Added opportunity tracking, group quantities, community discussion, member profiles, follows and moderation controls.
- Preserved project negotiation, version approvals, workspace, team discussions and demo payment behavior.
- Added a web manifest, offline recovery page and separate marketplace browser test. No offline writes.
- Expanded the original ten backend tests to thirteen. See [test evidence](TESTING_REPORT.md) for coverage and gaps.

Back up SQLite before upgrading. Existing project records remain in the original tables. New tables are documented in [the schema](DATABASE_SCHEMA.md).

- Added a marketplace histogram and spending slider for current fixed-price sales.

- Listing details now rank cheaper options by matching condition and price. Pair comparisons preserve the shortlist.
