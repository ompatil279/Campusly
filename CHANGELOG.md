# Changes

## 27 December 2026 · Evaluation build

- Added a responsive white and blue homepage, search entry, account screens, dashboard sections and dark theme refinements.
- Added member listings, photos, saved searches, comparisons, price alerts, private offers and two-sided handoff confirmations. Added service reviews, rental returns, wanted posts and exchanges.
- Added opportunity tracking, group quantities, community discussion, member profiles, follows and moderation controls.
- Preserved project negotiation, version approvals, workspace, team discussions and demo payment behavior.
- Added a web manifest, offline recovery page and separate marketplace browser test. No offline writes.
- Expanded the original ten backend tests to thirteen. See [test evidence](TESTING_REPORT.md) for coverage and gaps.

Back up SQLite before upgrading. Existing project records remain in the original tables. New tables are documented in [the schema](DATABASE_SCHEMA.md).
