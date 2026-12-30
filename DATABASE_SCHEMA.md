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

## V2 public previews

The additive previews table references exactly one listing or project per row with a unique foreign key. It starts empty. The owner must confirm the current title. GET /options returns up to three titles per supported category and no IDs, member details, files, descriptions or prices. The title itself is public until removed, so keep private information out of it. Private invitations, unavailable inventory, expired posts and suspended owners are excluded. Project edits and reservation, hiding, closing or relisting a product clear its consent. Already seen copies cannot be recalled.

The existing campus_preferences JSON can store a layout object with order, hidden and pinned arrays of validated section names. POST /campus/layout updates only this object for the current member. Older records without a layout continue to use section preferences.

product_filters stores up to twenty named filter sets per account. Criteria use the same validation as discovery. Reads and removal are restricted to the owner.

price_targets stores at most one private limit per account and listing. A matching price drop creates one in-app alert and clears that limit in the same transaction. Hiding, relisting, closing or reserving the listing also clears limits.

flash_deals retains the regular price and absolute server expiry. Inventory reads and mutations restore expired prices in the same write transaction. Existing offers retain their submitted amount.

### Auctions
Startup creates auctions and bids. Each listing has at most one auction. The
deadline uses server epoch seconds. BEGIN IMMEDIATE serializes bid versions
and closure. A 15-second sweep and marketplace requests settle due auctions.
A qualifying high bid becomes one offer awaiting seller confirmation. Both
sides can cancel before the first handoff confirmation. Cancelled stock stays
closed. Back up before upgrading and settle outstanding auctions before rollback.

### Member stores
One store per owner. Store visits count non-owner opens, including repeats,
without a visitor log. Completed order totals are owner-only. Reviews come
from completed deals. Collections follow listing category, type and availability.
Unpublishing cascades to store images only. JPEG conversion removes metadata.

### Scheduled rentals
rental_terms records the unit, rate, quantity and half-open interval of each
new offer. Its deal price is the total in INR. Legacy daily offers without a
snapshot retain the day rate until approval converts them to a total.
rental_blocks excludes owner downtime. Request, approval and blackout checks
share BEGIN IMMEDIATE. Booked holds a window. The exclusive_deal index still
limits physical custody. A missed pickup expires on the next marketplace sync.

### Returns and disputes
return_reminders deduplicates in-app notices for both parties in the final
24 hours or on the next sweep if overdue. return_proof stores up to three
re-encoded condition images per party. rental_cases connects one order to one
moderation report. Only parties and moderators handling an open case can read
proof. Resolution restores return confirmation and revokes moderator access.
Photos remain with the order. Set a retention policy before production use.

### Package bookings
For a packaged service the provider configures Basic and optional Standard,
Premium and Custom tiers in listing details. Each tier allows one optional
paid extra. service_orders freezes the selected terms at offer time. The deal
price includes the extra. Only the buyer can record one simulated checkout on
a reserved booking. It uses the stored price and never contacts a processor.
Legacy services without tiers keep their offer flow.

### Negotiation privacy and expiry
offer_limits stores the server expiry of each new proposal. Default 72 hours,
range 1 to 720. Existing versions retain their prior project deadline rules.
The sweep and room reads expire pending offers. Approval checks time again
under the write lock. negotiation_notes is keyed by room and author. Reads
filter by the authenticated author. Blank saves delete notes. Notes never
enter the agreement, shared event history or notifications.

### Studio
task_plan adds optional metadata to existing tasks. Unplanned tasks default
to normal priority. A top-level task may depend on one earlier top-level
task in the same workspace. A subtask inherits its parent's prerequisite.
Relationships are fixed on creation and task moves validate both directions.

### Shared Studio
studio_notes stores one version-checked document per workspace. meetings
uses Unix seconds and minutes. Conflicts are checked per team. Current team
members can read both resources. Only a meeting author or project creator
can cancel an upcoming meeting. Team responses omit private room resources.

### Project messages
message_keys maps a sender, room and retry token to one message row.
A repeated send returns its original ID. Changing the body or reply with
the same token is rejected. History pages use the oldest ID as an exclusive
cursor and return up to 50 messages in increasing order. Drafts are local
to the tab and disappear on reload.

### Inbox
quiet_members suppresses last-seen and typing signals. inbox_settings and
starred_messages are private to one member. Project creators see new project
discussions as requests until they accept, reply or select a proposal. The
request label organizes conversations. It does not prevent an initial message.
Muting suppresses new message alerts while preserving unread counts.

### Order and team messages
channel_keys deduplicates sends by sender, conversation type and ID.
channel_reads tracks the highest read message ID for that member in that
conversation. Membership is checked before pagination and read updates.

### Passport
passports stores hidden sections, preferred first section and aggregate visit
count. Activity records are opt-in. Completed credits use original public
project titles and creator or contributor roles. First Sale requires a completed
sale as seller. First Collaboration requires a completed public project.
Successful Rental requires a completed rental. Trusted Contributor requires
five rated completed seller orders averaging at least 4.5. Hidden listings
are excluded. Badges reflect platform records only. The account verification
flag does not attest to college affiliation. Member links and QR codes require
sign-in. Export covers the owner's profile, settings and portfolio records.

### Team builder
openings are public role adverts attached to active Studio workspaces.
applicants records one state per role and member. The creator sees pitches.
Acceptance checks capacity and membership in one transaction. It grants
access to group discussions, notes and meetings. It does not add an agreement
party. Removing a role holder releases their seat. Matching uses visible
profile words and stated preferences. Availability overlap is a text hint.

Poll choices and event dates live in listing details. poll_votes stores one mutable choice per member and post. registrations records attendance. Only the organizer may view the roster or mark attendance.

Clubs require approval by a different moderator. club_members keeps private applications and acceptance, club_posts links listings. Revocation hides the directory entry and stops new club publishing. Existing posts remain subject to listing moderation. External document permissions must be managed separately.

Group orders use interests for quantities, group_choices for private customization, group_batches for immutable final unit prices and totals. The original target is capacity and the default minimum.

pickups retains the current version of a reserved order meeting in server local time. Only the buyer receives a ten-minute code. Rescheduling invalidates it and owner confirmation consumes it. Failed meetings can be reported before handoff.

alert_settings controls in-app saved-search frequency and campus quiet hours. search_hits deduplicates by user and listing. The 15-second sweep rechecks queued matches before grouping them into events. Other notification topics are inferred from event text.

## Schema versions
An unversioned development or main database starts at SQLite user_version 0. Version 1 applies the additive 001.sql baseline. Version 2 adds read indexes for listing viewers, offers, author versions, room audit and recent events. Keep versioned scripts immutable. Append future scripts to database.MIGRATIONS and include them in the container build. Startup rejects newer versions and rolls back failed migrations.
