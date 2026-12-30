# Campusly evaluation deployment

This release has been exercised locally. No hosted environment or live provider account was provisioned.

## Start

1. On Windows install Python 3.12 with the launcher and check `py -3.12 --version`. From the repository root run `start.cmd`. Alternatively follow the [virtual environment setup](README.md#run-with-python).
2. For a container evaluation use `docker compose up --build`. Compose exposes only loopback and stores SQLite on the campus-data volume. Do not remove the volume during upgrades.
3. Open http://localhost:8000 consistently. Check /options and register two test accounts in independent browsers. Publish a listing, send an offer, accept it and confirm from both accounts. Reload each account to verify the same final status.

## Upgrade and recovery

- Stop writes. Back up the existing SQLite file with `python manage.py backup NEW_PATH` using the application's DATABASE setting. Verify the copy with `python manage.py check` pointing DATABASE at the copy. Preserve existing uploads and protect the backup like the live database.
- Rehearse startup on a copy first. Startup applies pending versions from database.py in one transaction. Check existing project rooms, attachments and new listings. Restart with the original storage only after rehearsal succeeds.
- If checks fail, stop the service. Preserve failed state, restore the previous code and verified pre-upgrade database together, then repeat the smoke checks. Reconcile any intervening writes before reopening.

## Before public access

Use HTTPS and exact ORIGIN, WebSocket forwarding on /live and a single application worker. Keep secrets out of web assets. Review [operations](docs/operations.md) for admin promotion, SMTP, OAuth, model and sandbox payment configuration. Use a trusted device to check installation, offline fallback, sign-out and reconnection. The service worker handles root navigation failures only. Transactions require connectivity.

Require a backup restoration drill, moderator coverage, privacy and retention decisions, performance and accessibility checks, real-device testing and provider validation before public rollout. Inventory and private messages share a single SQLite deployment. Add pagination and plan distributed event delivery before scaling. Never collect payment credentials in chat. Marketplace handoffs have no settlement integration.

### V2 title previews

Apply the backup procedure above. Restart once to create previews from 001.sql. Confirm the showcase arrays at /options are empty before enabling the first public title. Test publication and withdrawal with a second, signed-out browser. To disable previews before reverting, withdraw shared titles. Earlier versions ignore the extra table. Restore the prior database only if an actual data rollback is necessary.

### V2 storefronts and auctions
Set ORIGIN to the exact browser origin so store and listing QR links resolve.
Back up before startup. The application adds store, image, auction and bid tables
and starts the deadline sweep. Keep the single worker running and check its
clock. During downtime deadlines still apply. The next startup settles overdue
auctions. Validate a private store link with a second test member after upgrade.

Choose the campus server time zone before accepting rentals. The schedule
uses local wall time with fixed hourly billing, intended for campuses without
daylight saving time. Keep the zone stable. Set TZ=Asia/Kolkata for Pune on
hosts with the time zone database installed. Check the label in the calendar.
Complete or cancel scheduled bookings before rolling back to pre-calendar code.

### Copilot
Local price checks and task hints run in the browser. Remote actions need
AI_ENDPOINT (HTTPS), AI_MODEL and AI_KEY on the server. Use a provider that
supports chat completions and image input for the optional photo feature.
Only confirmed text or a re-encoded photo is sent. The provider receives no
tools. Confirm provider retention terms before enabling external processing.
Tests use a mocked provider. No live account has been tested.

### Version 2 upgrade and rollback
1. Stop the writer and record the previous application revision. Set DATABASE to the original file and run `python manage.py check` then `python manage.py backup before-v2.db`. Protect this file and keep a separate copy.
2. Set DATABASE to that backup and run `python manage.py restore rehearsal.db`. The destination must be new. Set DATABASE to the rehearsal copy and start one worker. Expect schema version 2 and a schema_upgrade log on the first upgrade. Restart and verify sessions and listings. Use the campus timezone for pickup times and saved-search digests.
3. After a successful rehearsal, repeat startup with the original stopped database. Keep the backup until the change is accepted. Never lower user_version manually.
4. For rollback stop writes, preserve the upgraded file, point DATABASE to the untouched backup and run `python manage.py restore rollback.db`. Set DATABASE to rollback.db, run `python manage.py check` and start the previous revision. Confirm login and saved records before traffic resumes. Reconcile newer writes separately.

The [local release rehearsal](TESTING_REPORT.md) runs tests/release_smoke.py against a trusted previous checkout. It launches that checkout with the current Python environment. Use isolated test infrastructure and synthetic data. Never supply an unreviewed directory. Check provider configuration and device behavior separately before a hosted rollout.
