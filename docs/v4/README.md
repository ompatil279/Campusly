# Campusly 4.0

These screenshots show the local development build with synthetic accounts. V4 is under review.

## Order a mix of merchandise

Open a group buy in Marketplace. Choose **Add variant** for each combination of size, colour and printed name. A single participant can submit up to 12 lines. The estimate includes the whole batch when it finds the current price tier. It shows your subtotal and remaining capacity. No payment is collected.

The organizer sees all lines and a production breakdown by size and colour. Other participants see their own lines and the shared quantity and price. Before finalization, edit the quantities or withdraw the order. If anyone has changed the batch since it opened, reopen the listing, review the new price and reapply your changes. Unsaved edits are local to the form.

After the minimum is met, the organizer can finalize the batch. This locks the price and quantity. Use **Download CSV** to export production lines and their current status. The organizer marks a line packed. Only the buyer can confirm receipt of that line. Reopen the listing to see the other person's latest update.

![Organizer packing the first of two variants](packing.png)

![Buyer after confirming receipt on a phone-sized screen](collection.png)

## Plan with the team

In Workspaces, open **Team chat & members → Open whiteboard**. Choose a colour, type an idea and add a note. Drag the author area to move a note or focus it and use the arrow keys. Hold Shift for bigger steps. Toggle **Draw** to sketch and turn it off to pan on small screens. **Undo my stroke** removes your last stroke.

![Two members planning on the shared whiteboard](whiteboard.png)

All current teammates can move notes. The author or project owner can delete a note. Closed and disputed projects are read-only. Boards hold 160 objects. Each note can contain up to 80 characters and each stroke stores up to 256 points. Each move or stroke is saved when the pointer is released. A stale move is rejected and the board refreshes. There is no offline queue. Live updates use the existing single-process WebSocket server.

## Upgrade and rollback

1. Stop the app and set `DATABASE` to the intended SQLite file. Use the same environment for the following commands. Keep snapshots outside the checkout.
2. Run `python manage.py check` and `python manage.py backup /secure/path/pre-v4.db` with a new destination path.
3. Start the V4 server with one worker. The normal startup migration applies 004 and 005 in order. The Dockerfile copies all numbered SQL migrations. No manual SQL is required.
4. Run `python manage.py check` again. Inspect an existing group order and open a team board. Migration 004 copies previous choices into group_lines, preserves interests and finalized prices, drops group_choices, and adds group_revisions. Existing lines start queued because previous releases did not record packing. Migration 005 adds board_versions, board_objects and an index for incremental reads.
5. For rollback stop V4, point `DATABASE` at the snapshot and run `python manage.py restore /secure/path/restored.db` with a new destination path. Set `DATABASE` to the restored file, run `python manage.py check` and start the previous release. The snapshot excludes writes made after backup. Retain the V4 database separately.

## Reproduce the checks

Use the development requirements and a local Chromium executable. Set `CHROME` if the executable is outside the normal search path. Run from the repository root.

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p meeting_polls.py -v
node --test tests/*.cjs
for file in web/*.js; do node --check "$file" || exit 1; done
for file in tests/browser.py tests/*_browser.py; do python "$file" || exit 1; done
python tests/board_payload.py
python tests/roles_benchmark.py
python tests/release_smoke.py /path/to/trusted-main-checkout
```

The browser runs used synthetic local data. They exercised desktop and emulated phone widths. The release rehearsal upgraded a temporary database, restarted the server and restored a snapshot under the earlier release. The recovery test also checked migration of a finalized custom order. Physical devices, hosted deployment, container builds and multi-worker operation were outside these checks.

## Local performance samples

| Measurement | Main 4086a39 | V4 c602aa9 |
|---|---:|---:|
| Warm Market render and layout, median of 30 | 7.85 ms | 5.40 ms |
| Owner role query, median of 100 | 0.602 ms | 0.642 ms |
| Owner role SQL statements per read | 1 | 1 |

These are individual local runs. Timing varies with machine load. The Market diagnostic measures render and layout only. These samples do not establish a production speedup.

The board test compares response bodies for the same 50-note board after one move. The full snapshot was 5,396 bytes, the incremental update was 292 bytes and a subsequent unchanged read was 30 bytes. Headers, compression and WebSocket traffic are excluded.
