# Campusly V3

The active V2 branch remains the integration branch. This first V3 milestone targets recruitment.
No migration or new services are required.

- 00 Measure the cost of listing roles and inspect closure behavior.
- 01 Refresh connected clients on closure after the transaction commits.
- 02 Remove extra applicant queries while keeping pitches private.
- 03 Check the live workflow across browser sessions, including a narrow viewport.

Reassess the next bottleneck after these checks. Keep hosted and physical device results separate.

## Deployment and follow-up

Phases 00–03 verified locally against the integration branch. Deploy teams.py and
web/teams.js together using the existing Python service and restart the app.
No schema, data conversion or environment changes. Verify the live refresh through
the hosted WebSocket proxy before release. No hosted test or release performed here.

Next candidate after inspection of market.py and web/exchange.js is order history.
The server returns all participant deals even when the browser shows just the first page.
Measure response bytes before changing this contract. Keep search across all pages,
unread badges, participant access and pickup visibility in regression coverage.

## Order loading

05 Add opt-in summaries and fetch the selected order with its chat.
06 Use the summary mode for browser refreshes and verify search and pickup details.
Deploy the server first. Old clients can continue using the full state.
Server pagination remains separate because dashboard totals and inbox search need all summaries.

07 Keep Create available while dismissal refreshes the order list. Test with the
state response deliberately held until after Create opens.

## Pickup coordination

08 Show the participant's active pickup plans in time order and link to the matching conversation.
09 Download an agreed pickup as a calendar event. Recheck agreement and version at download.
Both changes use the existing pickups table. Deploy Python routes before browser assets.

10 Allow optional calendar reminders for confirmed meetings. Deploy server before
browser assets. Alerts depend on calendar import and device notification settings.

## Project follow-up
11 Filter open projects by whether the student has already started a conversation.
12 Show personal conversation status and resume the right room from the project card.
Both use existing state and need no migration.

## Skills and discovery
13 Show each project's skill coverage and sort by the fraction of listed skills matched.
14 Explore the most requested skills in the current results and drill down to exact matches.
Use existing public project terms and the viewer's own profile. Deploy JS and CSS together.

## Marketplace decisions
15 Compare listings directly from the marketplace or product filters. Preserve the first three selections.
16 Build a private budget from saved listings, track remaining funds and calculate a shared purchase.
Both features use existing authenticated state and require no database migration.

- 17 · Price explorer and category limits · TESTED
- 18 · Alternatives and pair previews · NOT STARTED
