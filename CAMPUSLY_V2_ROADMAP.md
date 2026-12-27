# Campusly 2.0 delivery order

Work against feat/campusly-v2-upgrade. Verify each change before starting the next. The scope below is requested work, not a list of shipped features.

## 00 · Repository Inspection And Baseline

Inspect the latest GitHub repository before making changes.

Read:

- README.md
- DEVELOPMENT_STATUS.md
- FEATURE_ROADMAP.md
- PROJECT_AUDIT.md
- TESTING_REPORT.md
- DATABASE_SCHEMA.md
- DEPLOYMENT_GUIDE.md
- CHANGELOG.md
- server.py
- web/index.html
- web/style.css
- web/campus.css
- web/app.js
- web/campus.js
- web/exchange.js
- web/icons.js
- Existing tests
- Existing GitHub Actions workflows

Identify:

- Fully implemented features.
- Partially implemented features.
- Missing functionality.
- Broken user journeys.
- Frontend inconsistencies.
- Performance bottlenecks.
- Database limitations.
- Mobile responsiveness problems.
- Security and privacy gaps.
- Duplicate functionality.
- Uncommitted or concurrent changes.

Preserve the existing FastAPI, SQLite and browser-based
architecture unless a justified migration is necessary.

Maintain compatibility with Python 3.12, start.cmd,
Docker and existing browser workflows.

Create a new development branch from the latest main.

Branch:
feat/campusly-v2-upgrade

Create or update:

- CAMPUSLY_V2_ROADMAP.md
- DESIGN_SYSTEM.md
- DEVELOPMENT_STATUS.md
- FEATURE_MATRIX.md
- ACCEPTANCE_TESTS.md

Record baseline screenshots and actual test results.

## 01 · Complete Visual Design System

Create a consistent, professional design language across
the entire application.

Design inspiration:

- Apple Store.
- Apple iOS.
- Linear.
- Airbnb.
- Stripe.
- Vercel.
- Modern premium SaaS products.

Develop an original Campusly visual identity.

PRIMARY COLOUR SYSTEM

Royal Blue       #0066FF
Deep Blue        #0047CC
Light Blue       #EAF3FF
Background       #F6F8FC
Surface          #FFFFFF
Primary Text     #101828
Secondary Text   #667085
Border           #E4E7EC

DARK MODE

Background       #080D17
Surface          #111827
Elevated Surface #1B2435
Primary Accent   #5294FF
Primary Text     #F8FAFC

Design requirements:

- White and blue primary theme.
- Consistent typography.
- Premium spacing system.
- Floating navigation.
- Rounded interactive cards.
- High-quality imagery.
- Subtle glass effects.
- Soft realistic shadows.
- Professional monochrome icons.
- Consistent corner radius.
- Responsive grid system.
- Accessible contrast.
- Light and dark themes.
- Reusable CSS design tokens.
- Responsive typography using clamp().
- Compact and comfortable density options.

Create reusable components for:

- Buttons.
- Input fields.
- Search bars.
- Dropdowns.
- Selection controls.
- Cards.
- Dialogs.
- Bottom sheets.
- Toast notifications.
- Tooltips.
- Navigation.
- Tabs.
- Progress indicators.
- Status badges.
- Skeleton loaders.
- Empty states.
- Error states.
- Confirmation dialogs.

Remove unnecessary gradients, visual clutter, excessive
borders, repetitive cards and generic dashboard styling.

## 02 · Cinematic Landing Page

Redesign the landing page to create a memorable first
impression while keeping it simple and fast.

Hero headline:

"Everything your campus needs."

Supporting headline:

"Discover products, earn through your skills,
find teammates and build something remarkable."

Primary actions:

- Explore Campusly
- Start Selling
- Post a Project

Create a premium interactive hero composition containing:

- Floating product photography.
- Project proposal previews.
- Student portfolio previews.
- Miniature conversation previews.
- Interactive category cards.
- Subtle perspective depth.
- Smooth scroll transitions.
- Responsive parallax movement.

Create a universal search bar with rotating contextual
suggestions.

Examples:

"Find a calculator under ₹700"
"Find a Flutter developer"
"Rent a camera for tomorrow"
"Find a hackathon teammate"

Landing page sequence:

01. Floating navigation.
02. Hero section.
03. Interactive category showcase.
04. Trending marketplace products.
05. Recently posted projects.
06. Discover student businesses.
07. Popular student services.
08. Campus opportunities.
09. Team formation.
10. How Campusly works.
11. Safety and privacy.
12. Frequently asked questions.
13. Final call to action.
14. Professional footer.

Use actual database content when available.

Clearly label illustrative previews.
Never invent platform statistics or testimonials.

## 03 · New Navigation And Application Shell

Create a consistent application shell.

DESKTOP

Left navigation:

- Home
- Explore
- Marketplace
- Projects
- Services
- Opportunities
- Community
- Messages
- Workspace
- Saved
- Profile

Top navigation:

- Universal search.
- Campus selector.
- Create button.
- Notifications.
- User profile.
- Theme switcher.

MOBILE

Bottom navigation:

- Home
- Explore
- Create
- Messages
- Profile

The central Create button opens a premium animated
bottom sheet.

Available actions:

- Sell Product
- Request Product
- Rent Product
- Exchange Product
- Offer Service
- Post Project
- Find Teammate
- Create Opportunity
- Create Community Post
- Report Lost Item
- Start Group Order

Add:

- Command palette using Ctrl+K.
- Keyboard navigation.
- Breadcrumb navigation.
- Recently visited pages.
- Persistent navigation preferences.
- Deep-link support.
- Browser back-button compatibility.
- Mobile gesture support.

## 04 · Personalized Smart Home

Redesign the authenticated home screen.

Show relevant content according to user activity.

Create modular sections for:

- Personalized greeting.
- Continue where you left off.
- Pending actions.
- Active conversations.
- Recommended products.
- Recommended projects.
- Active negotiations.
- Upcoming deadlines.
- Matching opportunities.
- Recently viewed items.
- Campus announcements.
- Recommended collaborators.
- Saved searches.

Add customizable dashboard functionality.

Users can:

- Rearrange sections.
- Hide sections.
- Pin important sections.
- Restore default layouts.
- Choose compact or comfortable view.
- Save preferences across sessions.

Implement drag-and-drop with keyboard-accessible
alternatives.

Avoid displaying irrelevant financial metrics to users
who have never conducted transactions.

## 05 · Next-Generation Marketplace

Upgrade the marketplace into a visual product discovery
experience.

Implement:

- Image-first responsive product grids.
- Quick product previews.
- Product detail galleries.
- Full-screen image viewer.
- Product comparison drawer.
- Swipe-based discovery.
- Advanced search filters.
- Server-side pagination.
- Recently viewed products.
- Similar products.
- Saved filter combinations.
- Price history charts.
- Target price alerts.
- Product availability indicators.
- Seller response information.
- Product condition grading.
- Pickup preferences.

NEW FEATURE — PRODUCT BUNDLES

Allow sellers to combine multiple items into a bundle
with a discounted total price.

NEW FEATURE — FLASH DEALS

Allow sellers to create time-limited discounts with
automatic expiry.

NEW FEATURE — AUCTIONS

Implement:

- Starting bid.
- Minimum bid increment.
- Auction deadline.
- Bid history.
- Reserve price when disclosed appropriately.
- Automatic auction closure.
- Winner notification.
- Seller confirmation.
- Cancellation policies.

Use server-side timestamps and atomic database updates.

Prevent duplicate bids, stale bids, conflicting sales
and self-bidding.

NEW FEATURE — STUDENT STOREFRONTS

Allow students and student businesses to create their
own storefront.

Include:

- Store name.
- Cover image.
- Logo.
- Description.
- Product collections.
- Services.
- Customer reviews.
- Availability.
- Store policies.
- Shareable store URL.
- QR code.
- Store analytics.

## 06 · Rental And Booking Engine

Complete the existing rental and service workflows.

Implement an interactive availability calendar.

Rental features:

- Start and end date selection.
- Hourly and daily rental options.
- Availability management.
- Automatic rental price calculation.
- Booking request.
- Booking approval.
- Booking cancellation.
- Return reminders.
- Return condition photographs.
- Damage reporting.
- Dispute initiation.
- Rental history.

Prevent overlapping accepted bookings.

Implement availability checks inside database
transactions.

SERVICE BOOKING

Complete the existing service package functionality.

Support:

- Basic package.
- Standard package.
- Premium package.
- Custom package.

Each package must include:

- Price.
- Delivery time.
- Included deliverables.
- Revisions.
- Optional extras.

Ensure selected service packages determine the actual
stored booking terms and demo checkout amount.

## 07 · Live Deal Room

Transform existing negotiation screens into a dedicated
interactive Deal Room.

Desktop layout:

Left panel:
- Conversation history.

Centre panel:
- Current negotiation.
- Real-time messages.
- Interactive offers.
- Shared files.

Right panel:
- Current terms.
- Budget.
- Deadline.
- Deliverables.
- Changes.
- Agreement status.

Implement:

- Side-by-side proposal comparison.
- Price negotiation timeline.
- Requirement difference highlighting.
- Offer expiry.
- Counteroffer history.
- Proposal withdrawal.
- Private negotiation notes.
- Agreement preview.
- Mutual confirmation.
- Version-locked finalization.
- Downloadable PDF agreement.

Use server-authoritative agreement versions.

Reject expired or superseded offer approvals.

Prevent multiple contributors from being assigned
the same exclusive project.

Maintain full agreement and change history.

## 08 · Campusly Studio

Create a professional collaborative project workspace.

Features:

- Project overview.
- Interactive Kanban board.
- Drag-and-drop tasks.
- Task dependencies.
- Subtasks.
- Due dates.
- Priority levels.
- Calendar view.
- Timeline view.
- Milestones.
- Collaborative notes.
- Project discussions.
- File version history.
- Deliverable submissions.
- Revision requests.
- Meeting scheduling.
- Project activity timeline.
- Completion checklist.
- Progress reports.

Create different workspace views for:

- Project creator.
- Contributor.
- Team member.

Maintain access restrictions for private agreements,
payments and personal conversations.

Add a project health indicator derived from actual
deadlines, incomplete tasks and overdue milestones.

## 09 · Premium Messaging Experience

Upgrade the existing messaging interface.

Include:

- Modern conversation list.
- Smooth message transitions.
- Message reactions.
- Replies.
- Voice messages.
- Attachment previews.
- Image galleries.
- File sharing.
- Conversation search.
- Pinned messages.
- Starred messages.
- Draft messages.
- Unread counters.
- Typing indicators.
- Read receipts.
- Presence privacy controls.
- Archive and mute.
- Conversation folders.
- Message requests.
- Spam reporting.

Create conversation filters:

- All
- Unread
- Marketplace
- Projects
- Services
- Teams
- Archived

Implement:

- Automatic WebSocket reconnection.
- Message deduplication.
- Delivery acknowledgements.
- Retry failed messages.
- History pagination.
- Reliable message ordering.
- Cross-session synchronization.

Never expose private messages to unauthorized users.

## 10 · Campusly Passport

Create a professional student identity and portfolio.

Include:

- Student profile.
- College verification status.
- Department.
- Academic year.
- Skills.
- Experience.
- Certifications.
- Project gallery.
- GitHub links.
- Achievements.
- Completed projects.
- Completed marketplace deals.
- Reviews.
- Community contributions.
- Availability.

Add:

- Personal portfolio URL.
- QR-based profile sharing.
- Downloadable portfolio PDF.
- Custom profile layout.
- Section privacy controls.
- Data export.
- Profile analytics.
- Collaborative project credits.

Create verified achievement badges based on actual
platform records.

Examples:

- First Sale
- First Collaboration
- Trusted Contributor
- Successful Rental
- Community Helper
- Project Mentor

Never award verified badges using unsupported claims.

## 11 · Smart Team Builder

Develop a dedicated team formation engine for:

- Hackathons.
- Startups.
- Research.
- College clubs.
- Technical competitions.
- Open-source projects.
- Independent projects.

Allow team creators to specify required roles.

Example:

- 1 Flutter Developer.
- 1 Backend Developer.
- 1 Machine Learning Engineer.
- 1 UI/UX Designer.

Show:

- Filled positions.
- Missing skills.
- Available applicants.
- Matching contributors.
- Experience compatibility.
- Availability overlap.
- Team application status.

Create explainable recommendations using:

- Skill relevance.
- Availability.
- Interests.
- Portfolio relevance.
- Preferred roles.
- Collaboration preferences.

Include:

- Team invitations.
- Applications.
- Acceptance and rejection.
- Team chat.
- Shared workspace.
- Team availability calendar.

## 12 · Campusly Ai Copilot

Create a contextual AI assistant integrated within
the application.

Implement:

- Natural language marketplace search.
- Product photograph-based listing drafts.
- Product description improvement.
- Category recommendations.
- Comparable listing price suggestions.
- Project budget estimation.
- Project requirement refinement.
- Proposal writing assistance.
- Negotiation summaries.
- Task generation.
- Portfolio recommendations.
- Opportunity matching.
- Translation assistance.

Support English, Hindi and Marathi where feasible.

Add contextual AI actions directly inside relevant
screens.

Examples:

- Improve this listing.
- Suggest a fair price.
- Explain this offer.
- Compare these proposals.
- Generate milestones.
- Find suitable teammates.
- Summarize this conversation.

Use the existing optional AI integration where possible.

Prefer free or locally available models.

Provide clear unavailable states when a provider is
not configured.

Never disclose private conversations to external AI
providers without appropriate user consent.

Require user confirmation before publishing generated
content or modifying an agreement.

## 13 · Campusly Radar And Campus Community

Build a personalized campus discovery feed.

Include:

- Campus events.
- Student businesses.
- Upcoming workshops.
- Hackathons.
- Club recruitment.
- Trending products.
- Urgent requirements.
- Student achievements.
- Technical discussions.
- Internship opportunities.

Add an optional campus map displaying approved public
locations and approximate pickup zones.

Implement:

- Campus filters.
- Department filters.
- Category filters.
- Following feed.
- Saved posts.
- Polls.
- Comments.
- Community moderation.
- Event registration.
- Attendance confirmation.
- Calendar integration.

CLUB MANAGEMENT

Allow authorized club representatives to:

- Create club profiles.
- Publish announcements.
- Manage memberships.
- Create events.
- Recruit volunteers.
- Manage applications.
- Share documents.
- Publish committee details.
- Track registrations.

## 14 · Smart Campus Commerce

Introduce additional student-focused features.

14.1 GROUP ORDER MANAGEMENT

Extend group buying with:

- Minimum order quantities.
- Variable pricing tiers.
- Size selection.
- Colour selection.
- Custom names.
- Individual order confirmation.
- Participant order tracking.
- Organizer dashboard.
- CSV and Excel-compatible export.
- Order deadline.
- Final quantity summary.

Support use cases such as college hoodies, club
merchandise, jerseys and project components.

14.2 CAMPUS PICKUP COORDINATION

- Select pickup location.
- Suggest meeting time.
- Confirm meeting.
- Reschedule.
- Generate one-time handover confirmation.
- Confirm successful exchange.
- Report failed pickup.

14.3 SMART REQUEST MATCHING

Automatically identify relevant matches between:

- Wanted products and available products.
- Lost items and found items.
- Project requirements and student skills.
- Rental requests and available equipment.

14.4 PRIVACY-CONTROLLED REQUESTS

Allow users to hide their public identity when posting
eligible requirements.

Maintain internal accountability and moderation records.

## 15 · Notification And Activity Centre

Create a unified notification centre.

Categories:

- Messages.
- Offers.
- Projects.
- Orders.
- Rentals.
- Opportunities.
- Teams.
- Community.
- Account.
- System.

Add:

- Notification grouping.
- Mark all as read.
- Actionable notifications.
- Notification preferences.
- Quiet hours.
- Deadline reminders.
- Saved search alerts.
- Price alerts.
- Daily and weekly digests.
- Push notifications where configured.

Implement reliable scheduled processing where supported.

Prevent duplicate notification delivery.

## 16 · Business And Personal Analytics

Create meaningful analytics dashboards using actual
stored activity.

Seller analytics:

- Listing views.
- Unique interested users.
- Offers received.
- Conversion rate.
- Most viewed products.
- Average response time.
- Completed sales.
- Revenue from confirmed records.

Contributor analytics:

- Proposals submitted.
- Accepted proposals.
- Completed projects.
- Average delivery duration.
- Client reviews.
- Skill demand.
- Project earnings.

Buyer analytics:

- Purchase history.
- Saved products.
- Spending categories.
- Price watchlists.
- Rental history.

Include:

- Interactive line charts.
- Bar charts.
- Category breakdowns.
- Calendar heatmaps.
- Date filters.
- CSV exports.
- Drill-down views.

Clearly separate demo transactions from real financial
activity.

## 17 · Advanced Mobile Experience

Optimize the application for Android and iOS browsers.

Implement:

- Native-style navigation.
- Full-screen mobile dialogs.
- Swipeable image galleries.
- Bottom sheets.
- Sticky purchase buttons.
- Mobile-friendly filters.
- Pull-to-refresh where appropriate.
- Safe-area support.
- Keyboard-aware forms.
- Responsive chat composer.
- Touch-friendly controls.
- Progressive Web App installation.
- Offline public application shell.
- Network reconnection indicators.

Test layouts at:

- 320px.
- 360px.
- 390px.
- 430px.
- 768px.
- 1024px.
- 1440px.
- 1920px.

Prevent horizontal overflow, overlapping controls,
clipped content and inaccessible actions.

Never cache private conversations or sensitive
information in public offline caches.

## 18 · Premium Motion And Visual Polish

Add consistent micro-interactions throughout Campusly.

Include:

- Smooth page transitions.
- Animated active navigation.
- Card elevation.
- Interactive image zoom.
- Button press feedback.
- Animated wishlist controls.
- Expandable panels.
- Smooth accordion transitions.
- Bottom sheet transitions.
- Toast animations.
- Drag-and-drop feedback.
- Animated progress bars.
- Skeleton loading.
- Contextual success animations.
- Subtle 3D tilt on selected desktop cards.

Keep animations short and purposeful.

Respect prefers-reduced-motion.

Avoid unnecessary animation libraries.

Measure rendering performance before and after changes.

## 19 · Database And Backend Improvements

Review existing backend architecture.

Gradually separate server.py into maintainable modules
when justified by existing code complexity.

Suggested structure:

- Authentication
- Users
- Marketplace
- Projects
- Messaging
- Negotiations
- Workspaces
- Rentals
- Opportunities
- Communities
- Notifications
- Analytics
- Administration
- Database utilities

Preserve existing API contracts.

Implement:

- Versioned database migrations.
- Foreign key enforcement.
- Appropriate database indexes.
- Pagination.
- Atomic transactions.
- Idempotent critical operations.
- Consistent API errors.
- Background job handling.
- Backup and restore utilities.
- Structured application logging.

Maintain compatibility with the existing SQLite
development environment.

Plan PostgreSQL migration separately if justified by
measured scaling requirements.

## 20 · Testing And Release Readiness

Run the existing tests using the documented environment.

Install development dependencies in a virtual environment.

Commands:

python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m playwright install chromium
python tests/browser.py
python tests/exchange_browser.py

Add additional tests for every new feature.

Verify using independent accounts:

- Buyer.
- Seller.
- Project creator.
- Contributor.
- Service provider.
- Rental owner.
- Rental customer.
- Club administrator.
- Platform administrator.

Test:

- Complete marketplace transactions.
- Negotiation concurrency.
- Agreement version consistency.
- Rental booking conflicts.
- Service package pricing.
- Auction closure.
- Group order quantity calculations.
- WebSocket recovery.
- Unauthorized data access.
- Mobile responsiveness.
- Data persistence.
- Accessibility.
- Browser refresh.
- Application restart.
- Database migration.
- Backup restoration.

Capture genuine screenshots of completed screens.

Update:

- TESTING_REPORT.md
- DEVELOPMENT_STATUS.md
- CHANGELOG.md
- DEPLOYMENT_GUIDE.md
- FEATURE_MATRIX.md
