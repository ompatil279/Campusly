# Campusly baseline · 26 December 2026

Reviewed main at 5d67c86aad0d226b6dc7665e8e49fbe728bee714 including the merged upload hardening. The repository contains the FastAPI application, SQLite bootstrap, browser client, optional Google, AI and Stripe test adapters, operator scripts, Compose, mobile browser launchers, documentation and tests. The upload CI job is narrower than the full test suite.

## Preserve

- Existing requester and contributor rooms, same-version approvals, PDFs, tasks, chat, private downloads, groups, reviews and simulated ledger.
- Session, origin and role checks, blocked users, admin audit and isolated upload regression tests.
- Windows launcher, Python 3.12 and single-process Docker entry point.

## Gaps at baseline

The first page is sign-in only. Explore shows project briefs. There is no product inventory, reservation or return lifecycle, service catalog, opportunity feed or group buying. The client refreshes a broad authenticated snapshot. Images, orders and any public preview must avoid leaking that snapshot. Local rate limits and WebSockets cannot span replicas. Mobile bundles are launchers. No evidence of production hosting or live provider onboarding.

## Acceptance method

Freeze the 14 workflows in Part 23 before coding. Count a workflow once if an integrated test exercises the named transition with persisted data, independent roles where relevant and an asserted outcome. Browser emulation is reported separately from physical cross-device checks. The pass fraction measures these workflows only. Feature completeness, performance and deployment require separate evidence.
