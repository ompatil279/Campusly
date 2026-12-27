# Changes

## 28 December 2026 · V2 draft

- Added saved appearance and dashboard layouts, landing categories and keyboard navigation.
- Added filtered paging, galleries, price targets, bundled sales and timed discounts.
- Added auctions with seller approval and member storefronts with branding, grouped inventory, QR links, reviews and owner analytics.
- Added calendar bookings, returns, private photo evidence, damage cases, priced service tiers and simulated service checkout.

## 27 December 2026 · Evaluation build

- Added a responsive white and blue homepage, search entry, account screens, dashboard sections and dark theme refinements.
- Added member listings, photos, saved searches, comparisons, price alerts, private offers and two-sided handoff confirmations. Added service reviews, rental returns, wanted posts and exchanges.
- Added opportunity tracking, group quantities, community discussion, member profiles, follows and moderation controls.
- Preserved project negotiation, version approvals, workspace, team discussions and demo payment behavior.
- Added a web manifest, offline recovery page and separate marketplace browser test. No offline writes.
- Expanded the original ten backend tests to thirteen. See [test evidence](TESTING_REPORT.md) for coverage and gaps.

Back up SQLite before upgrading. Existing project records remain in the original tables. New tables are documented in [the schema](DATABASE_SCHEMA.md).
