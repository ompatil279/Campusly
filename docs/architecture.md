# Campusly architecture

The browser and mobile shells use the same origin. FastAPI owns authorization. One process manages WebSocket subscriptions and an SQLite database on persistent storage. Use one worker. For horizontal scaling migrate to PostgreSQL, shared event delivery and private object storage before adding replicas.

## Data flow

1. Registration issues a random HttpOnly cookie. Only the hash enters sessions. GET /state returns user-specific state and public directory data.
2. A creator publishes a project or invites a single member. A room pairs one contributor with its creator. Drafts are private. Each proposal appends a version. Two distinct confirmations of the latest version select a single workspace in one write transaction. Later changes create new versions.
3. Messages, files and approvals require participant checks. WebSockets carry refresh hints. Clients fetch authorized content over HTTP.
4. Ledger entries reference the version they were requested under. Simulated payments never reach a bank. A real marketplace provider needs separate onboarding, identity checks, signed and deduplicated webhooks, reconciliation and refund controls.

Run the idempotent 001.sql on startup. Back up the database before upgrades. Use SQLite online backup for live databases. Files are stored inside the database. Access checks are in the application, not native row-level policies.
