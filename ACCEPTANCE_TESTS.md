# V2 acceptance and scoring

Each gate earns five points only after all of its named checks pass. Each gate counts once. This sample of product acceptance is independent of the [older workflow metric](TESTING_REPORT.md). Unchecked gates need their own evidence. A passing sample never certifies the remaining roadmap.

| Weight | Verified gates at baseline | Remaining gates |
|---|---|---|
| Frontend 20 | None | F1 tokens, density and theme persistence across eight widths. F2 landing actions and categories. F3 keyboard navigation and history. F4 responsive galleries and mobile checkout |
| Backend 25 | B1 stored offers and exclusive reservation (test_order) | B2 date conflict and package pricing. B3 auction closure and inventory paging. B4 club and role permissions. B5 upgrade, restart and recovery |
| Workflows 25 | W1 proposal through completion (test_negotiation). W2 sale through review (exchange_browser) | W3 role matching to workspace. W4 storefront to pickup. W5 saved searches through notifications |
| Reliability 15 | T1 backend regression suite and both browser flows | T2 concurrent approval and reconnect. T3 physical device and cross-browser regression |
| Security 10 | S1 private file, order, chat and room denial (test_upload_security, test_order and test_negotiation) | S2 visibility, presence and AI consent |
| Release 5 | None | D1 migration, deployment smoke test and rollback rehearsal |

## Baseline evidence

At 4e4fb8a run the commands in TESTING_REPORT.md. The temporary database starts empty. See [original desktop](docs/v2/baseline.png). Use Python 3.12 and CHROME pointing to Chromium. Screenshots contain only test data.
Baseline rerun passed 13 backend tests, the project flow and the marketplace flow. No failed tests.
