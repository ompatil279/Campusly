# Campusly validation · 18 December 2026

This report covers the integrated development build. Tests ran against temporary databases. Screenshots use synthetic users and a fictional mapping project. No evidence here represents live marketplace activity, physical phone tests or production readiness.

| Phase | Implementation and files | Verification | Remaining work |
| --- | --- | --- | --- |
| 1 · Architecture | 001.sql, server.py, docs/architecture.md | Schema applied twice and foreign keys checked | SQLite single process. No PostgreSQL row policies or horizontal scaling. |
| 2 · Design | web/index.html, style.css, icons.js | Chromium desktop and 390 px mobile layout checks | Device accessibility, theme and haptic testing |
| 3 · Identity | identity.py, server.py, web/app.js | Independent signups, logout, suspension and offline service checks passed | Google and SMTP need live integration tests. Full account deletion and retention controls remain. |
| 4 · Marketplace | web/app.js, server.py | Published a project, inspected it as a second user, tested draft and invitation boundaries | More filter coverage and pagination |
| 5 · Negotiation | server.py, web/app.js | Counteroffer, duplicate approval and stale approval checks passed | Load tests under competing offers |
| 6 · Chat | server.py, web/app.js, 001.sql | Two browser sessions exchanged a live message. API tests checked team removal and private file isolation. | Physical networks, audio capture, delivered receipts, large chat history and malware scanning |
| 7 · Agreements | server.py, web/app.js | Both parties approved version 2. Agreement PDF header and third-party denial checked. | International font coverage and independent legal review |
| 8 · Workspace | server.py, web/app.js | Shared task appeared in the second session. API tests covered move, delivery, revision and closure. | Full calendar, richer team roles and structured milestone schedules |
| 9 · Payments | sandbox.py, server.py, tests/test_flow.py | Demo budget cap, fees, invoice, refunds, duplicate event and signature checks passed with mocked checkout | Test provider credentials, hosted callback and reconciliation. No live funds, escrow, payouts or UPI. |
| 10 · Assistant | assistant_api.py, web/app.js | Unconfigured provider returned 503. Matching uses local skill overlap. | Provider quality, privacy and cost checks. No continuous fraud model. |
| 11 · Dashboard | web/app.js, server.py | Dashboard rendered and unread count checked | Background push, scheduled reminders and deeper analytics |
| 12 · Trust | server.py, web/app.js | Review creation, dispute freeze and resumption passed | More dispute outcomes and moderation policy |
| 13 · Admin | server.py, manage.py, web/app.js | Denied unauthorized access, changed commission, resolved dispute, suspended user | Category and project administration and production monitoring |
| 14 · Testing | tests/test_flow.py, tests/browser.py | Six automated tests plus one Chromium end-to-end flow passed | Independent security review, abuse controls, broader browser and concurrency coverage |
| 15 · Delivery | Dockerfile, compose.yaml, start.cmd, android, ios, docs | Android debug build and v2/v3 signatures verified. YAML parsed. SQLite backup copy passed integrity and foreign key checks. | Docker runtime, Windows batch execution, Xcode build and real devices untested. No hosting, CI deployment or release signing. |

## Reproduction

Run the commands in README.md. The browser test captures sign-in, mobile discovery, negotiation, workspace and dashboard views. It uses two browser profiles on one machine, not separate physical devices. The automated tests use FastAPI TestClient and isolated SQLite files. A Starlette warning about the httpx test adapter is non-fatal.

## Scope

The interface uses browser JavaScript, CSS and Lucide with a FastAPI backend. Mobile artifacts are launchers for a hosted website. The suggested Next.js, Flutter, Supabase and Firebase stack has not been implemented. This build is suitable for local evaluation only.
