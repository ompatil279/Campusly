# Campusly

[Campusly 4.0 review guide, screenshots and upgrade instructions](docs/v4/README.md)

A student marketplace for products, services, rentals, opportunities and collaborative projects. One account can post work or contribute. This is a development build for evaluation with synthetic data. The repository has no hosted instance or live payments.

## Run on Windows

Install Python 3.12 with the Windows launcher, extract the repository and double-click **start.cmd**. Keep the command window open. The first run installs dependencies. Visit http://localhost:8000 and use **Get started**. Use localhost throughout because the app checks the browser origin.

## Run with Python

From the repository root in a Python 3.12 virtual environment, run:

```sh
python -m pip install -r requirements.txt
python -m uvicorn server:app --port 8000 --no-access-log
```

For Docker Compose 2.24 or later, run `docker compose up --build`. The optional .env file is read by Compose. For direct Python execution set environment variables in your shell. SQLite data is stored in the campus-data volume or locally in pact.db. Do not commit databases, secrets, signing keys or uploads.

## Try a project

1. Register in two independent browser profiles. Edit the second profile and add comma-separated skills.
2. In the first profile use **Post a project**. Save a draft to attach references. Enter the scope, deliverables, budget, deadline, payment milestones, revisions, rights and cancellation terms. Select a member for a private invitation or publish publicly.
3. In the second profile use **Explore → View → Negotiate**. Change a term and send the proposal. Use **Messages** to compare terms or counter. Each person must approve the same latest version. Messages alone never create an agreement.
4. Open **Workspace** to download the agreement, add tasks, submit work and review delivery. **Team chat** shares group history with members. Only the two signers have private room, file, ledger and agreement access.
5. Use **Payments** with demo amounts only. After approval of delivery, both parties can review each other. Use **Profile** to block or report a member.

## Documentation

- [Development status](DEVELOPMENT_STATUS.md) · [V2 roadmap](CAMPUSLY_V2_ROADMAP.md) · [Feature matrix](FEATURE_MATRIX.md) · [Acceptance evidence](TESTING_REPORT.md)
- [Deployment guide](DEPLOYMENT_GUIDE.md) · [Changelog](CHANGELOG.md) · [Schema](DATABASE_SCHEMA.md)
- [Earlier project validation](docs/validation.md)
- [Configuration, APIs, mobile builds and operations](docs/operations.md)
- [Architecture and storage](docs/architecture.md)
- [Bundled Lucide license](docs/lucide-license.txt)

## Tests

See the [release checks](TESTING_REPORT.md) for all five browser suites, the previous-version rehearsal and the physical phone checks still needed.

Install requirements-dev.txt in the virtual environment. Run `python -m unittest discover -s tests -v`. For the browser flow, install Chromium and set CHROME to the executable path or use `python -m playwright install chromium` without a system Chromium executable. Run `python tests/browser.py`. Run `python tests/exchange_browser.py` for the marketplace and offline flow on port 8343. The project test uses port 8342 and writes screenshots of synthetic records under build/.

## Project quick filters

In Projects, combine Saved only, Due within 7 days (today through seven days ahead, UTC), and No proposals with search and sorting. Reset clears the selection. The count covers matching open projects on the selected campus. Run `node tests/project_filters.cjs` to check the view and filter actions with synthetic projects.

## Choosing a project

Add comma-separated skills to your profile. In Projects, **Matches my skills** keeps projects sharing at least one whole skill. **For you** ranks by distinct matches, ignoring letter case and repeated spaces. **Fewest proposals** shows the least crowded listings first.

Bookmark two or three projects and select **Compare saved**. You can compare any open bookmarks on the selected campus, even if current search filters hide them. Compare budgets in their original currencies, deadlines in UTC, proposals, skills, difficulty, location and deliverables. “Other skills” lists project skills absent from your profile. The comparison uses existing project data and creates no new records.

## Planning project deadlines

The blue weekly chart counts open projects matching campus, search and filters before a day is selected. Each bar shows the number due that day. Choose a date to narrow the cards, choose it again to clear, or browse another week. Changing weeks clears the date selection. Dates follow UTC. Checked skill labels match your profile.

**Export deadlines** previews all open bookmarks on the selected campus regardless of the current search. Uncheck unwanted projects and download the .ics file. Import it into your preferred calendar as a one-time snapshot. Events include titles and dates, so use a private calendar. No calendar account connection or background sync is required.

## Order inbox

Under Orders & offers, choose **Offers to review** for incoming offers on your listings, **Unread threads** for orders with unread messages, or **Pickup orders** for reserved or booked non-service orders. Pickup orders can include orders without a meeting time. Totals cover your whole inbox. Choosing a shortcut clears search and role filters. Select it again to return to all orders.

Use **My listings** or **My requests** with search and stage filters. Sort by creation order or unread count. A live refresh keeps these choices for the current member only. Run `node tests/order_inbox.cjs` for the view and interaction checks.

## Shared budget planner

From Market or Saved items, open **Plan a budget**. Enter a whole-group limit or choose **Each person** to multiply an individual limit by the group size. Pin must-have sales, then use **Fit most items** to fill the remaining budget with the cheapest available choices. Pinned sales stay selected even above budget. **Undo fit** restores the previous selection until you manually change a choice or pin.

The chart shows the selected prices by category with rounded percentages. Above four categories it combines all but the largest three. Plans are local estimates cleared on closing. No offers, payments or reservations are created. Run `node tests/budget.cjs` for the planner checks.

## Price snapshot and offer preview

Open an available fixed-price sale in the selected campus scope. With at least three other eligible listings in the same category, the snapshot shows low, median and high asking prices and how many cost less. It excludes your own stock. A separate condition comparison appears when at least three listings match the condition and that subset differs from the category. These are asking prices for potentially different items.

Buyers can test a whole-rupee amount or a rounded discount preset against the most specific available median. The calculation stays in the dialog and never changes an offer, watch or listing. Run `node tests/prices.cjs` to check the comparison and preview.

## Saved shortlist

Open Saved to search bookmarked listings and projects together. The four counts update as you type. Available includes open listings and published projects through their end dates. Next 7 days combines listing expirations and project deadlines in chronological order, from today through six days ahead in UTC. Select a row to open its details. Unavailable includes expired, closed and hidden bookmarks still returned to your account.

Search and filters stay on this page during live refreshes. Reset clears them without removing bookmarks. Saved searches, product filters and the budget planner remain separate. Run `node tests/saved.cjs` for shortlist checks.

### Weekly planner

In Saved → Next 7 days, filter projects and listings separately. Blue dots indicate project deadlines and green squares indicate listing expirations. Select a date to narrow results, or select it again for the full week. Export .ics previews the current search, type and date selection before downloading private all-day events. Reopen the preview if your selection changes. Imported events are snapshots and do not sync automatically.

## Pickup timeline

Open Orders & offers → Pickup schedule. Search by title or meeting place and filter by reply status. Close together shows starts less than 15, 30 or 60 minutes apart, including proposals and meetings hidden by search. The default is 30 minutes. Campus times are displayed without device timezone conversion. Warnings do not estimate travel time or change orders. Reopen the schedule to refresh it. Confirmed meetings retain their calendar reminders.

Run `node tests/pickups.cjs` to check the timeline and filters.

## Team meeting planner

Open Workspaces → Team chat & members → Propose times. Choose two to six local starts and a duration. Current team members can see individual availability and update their replies. The board sorts free slots by available votes, then maybe votes, then earliest start. Calendar conflicts refer to the team's Campusly meetings only.

The poll author or project creator can book any future free option with at least one available vote. Booking creates one shared calendar entry and removes the poll and ballots. Refresh if votes or membership changed during confirmation. Cancelling also removes ballots. Expired polls disappear at the last start and are cleared on the next successful poll write for that team. Removing a member deletes their votes.

Startup applies migration 003 to existing databases. Run the API tests with `python -m unittest discover -s tests -p meeting_polls.py` with httpx installed, and ranking checks with `node tests/meeting_polls.cjs`.
