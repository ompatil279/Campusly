# Campus exchange schema

The idempotent 001.sql bootstrap adds tables without modifying existing project data. Back up before restarting. SQLite foreign keys are enabled per connection.

| Table | Contents and boundaries |
| --- | --- |
| listings, prices | Member-visible inventory, expiration, mode-specific terms, checks and price changes |
| pictures | Owner uploads. Decode, bound dimensions, resize, re-encode JPEG and authorize reads. Never include bytes in state. |
| deals, deal_chat | Listing owner and responder only. A partial unique index and write transaction allow one reserved or borrowed deal per listing. A sale finishes only after two distinct confirmations. Return confirmation is a separate round. |
| favorites, viewed, campus_preferences | Per-member bookmarks, last view, saved search strings and dashboard choices |
| following, interests, responses | Personal follows, likes, applications, group quantities and discussion. Only the organizer receives a participation roster. |
| Existing events, reports and audit | Private alerts, reports to moderators and action history |

The current read model returns visible listing metadata with authenticated state. Add server-side pagination and a distributed event transport before large-campus rollout. Transactions track handoffs only. They are not payment settlement records.
