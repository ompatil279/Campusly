# Configuration and operations

## Before hosting

Set ORIGIN to the exact public HTTPS origin without a trailing slash. Terminate TLS at a reverse proxy, forward WebSocket upgrades on /live and restrict the backend port. Use one worker because WebSocket state and rate limits live in process memory. Limit request sizes at the proxy, disable sensitive query logging, and secure backups separately. The Compose file binds only to loopback. It does not publish an internet URL.

Configure optional services using .env.example. Never place secrets in a web asset or mobile client.

| Environment keys | Purpose |
| --- | --- |
| DATABASE | Writable SQLite path. Defaults to pact.db locally or /data/campusly.db in Docker. |
| SMTP_HOST, SMTP_USER, SMTP_PASSWORD | SMTP over TLS on port 465. The username is the From address. Verification and password codes expire in 15 minutes. |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Register a web OAuth client with the exact ORIGIN followed by /google/callback. The email of an existing password account cannot be used for automatic linking. |
| AI_ENDPOINT, AI_MODEL, AI_KEY | A trusted HTTPS endpoint implementing the chat completions format. Only send text with consent. Review generated drafts before use. |
| STRIPE_TEST_KEY, STRIPE_WEBHOOK_SECRET | Test keys only. Subscribe to checkout.session.completed at ORIGIN followed by /stripe/webhook. The success page never marks a payment paid. A signed test webhook must match the registered session, amount and currency. Refunds are internal demo records only. |

Live checkout, UPI, seller payouts and escrow are disabled. Before any real payment work evaluate provider eligibility, marketplace onboarding, settlement, dispute handling, webhook retries and reconciliation. Do not use this version to transact.

## Operations

Register a trusted account and independently verify its owner. From the server with the same DATABASE variable, run `python manage.py promote EMAIL` to grant admin access or `python manage.py demote EMAIL` to remove it. This revokes existing sessions. For Compose prefix the command with `docker compose exec campusly`. Sign back in. Never grant admin access solely on an unverified email claim.

Back up with `python manage.py backup NEW_PATH`. Check the copy with `DATABASE=NEW_PATH python manage.py check` on Unix. For restoration stop writes, preserve the old database and any journal files, point DATABASE to a verified writable copy and restart. Run the checks again. Keep backups out of the public repository. The idempotent SQL bootstrap runs at startup. Use a new database for evaluation.

## HTTP and WebSocket API

Open /docs on the running server for OpenAPI or retrieve /openapi.json. For browser writes use the same origin, the session cookie and the X-Pact header with value 1. Send JSON for commands and multipart form data with field file for uploads. The payment webhook uses its provider signature instead.

| Path | Behavior |
| --- | --- |
| POST /auth/{action} | register, login, logout, confirm, verify, recover, reset. Registration uses name, email and password of at least 10 characters. |
| GET /state | Current identity, directory, visible projects, rooms, ledger, notifications and role-specific data. |
| POST /do/{action} | draft and publish take terms and optional invite and project p. discuss takes p and returns room r. offer takes r, terms and the latest version v if any. approve, reject and withdraw take r and v. |
| GET /room/{r} | Participant-only conversation, versions, approvals, tasks, file metadata and events. |
| POST /do/{action} | message takes r and body. task adds body and due. move takes id and status. submit, revise, dispute take body. complete and close require the creator. request takes label and amount. |
| GET /team/{r}, POST /team/{r}/{action} | Read group discussion, send body, add or remove member id. |
| POST /file/{kind}/{i}, GET /refs/{p}, GET /download/{i} | Upload to project or room, list references or download a file. Limit 5 MB. File extensions are restricted. Malware scanning is still needed. |
| GET /pdf/{kind}/{i} | Agreement by version ID or invoice by payment ID. |
| POST /suggest | Send a user-approved context string to the configured assistant. |
| WS /live | Session and origin required. Send ping for presence or a private room number for typing. On sync, reload authorized state. |

## Mobile launchers

Android requires API 26 or newer. Build with JDK 17+, Android SDK platform 35 and build tools 35.0.0, zip and Bash. Set ANDROID_HOME and run `bash android/build.sh`. Use build/Campusly-debug.apk for testing only. It opens a trusted HTTPS workspace in the default browser. It does not bundle the backend or a native marketplace. A phone cannot reach the developer's localhost over this launcher.

On macOS install XcodeGen and Xcode, run `cd ios && xcodegen generate`, open Campusly.xcodeproj, choose a signing team and run. The SwiftUI target also opens the workspace in the system browser. No App Store or Play Store release is configured.
