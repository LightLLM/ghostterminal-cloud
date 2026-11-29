# GhostTerminal Business Rule Catalogue

Extracted from the PHANTOM-9000 legacy reference engine (`backend/app/legacy/engine.py`) by the Soul Scanner. Every rule is verified by actual test execution against the legacy engine.

| Rule | Title | Status | Source | Test |
|---|---|---|---|---|
| R001 | Inventory cannot become negative | ✅ verified | `_cmd_inv_issu`, `_cmd_inv_trnf` | `test_r001_insufficient_stock` |
| R002 | Unknown inventory items are rejected | ✅ verified | item-existence checks in all ops | `test_r002_unknown_item` |
| R003 | Transfer quantities must not exceed available stock | ✅ verified | `_cmd_inv_trnf` | `test_r003_transfer_insufficient` |
| R004 | Invalid locations are rejected | ✅ verified | location validation blocks | `test_r004_invalid_location` |
| R005 | Internal transfers conserve total inventory | ✅ verified | `_cmd_inv_trnf` conservation | `test_r005_transfer_conserves` |
| R006 | Duplicate transactions are independently recorded | ✅ verified | `next_tx_id` counter | `test_r006_duplicate_transactions` |
| R007 | Rejected transactions preserve business state | ✅ verified | `_reject` handler | `test_r007_rejection_preserves_state` |
| R008 | Receiving inventory increases stock correctly | ✅ verified | `_cmd_inv_recv` | `test_r008_receive_increases` |
| R009 | Issuing inventory decreases stock correctly | ✅ verified | `_cmd_inv_issu` | `test_r009_issue_decreases` |
| R010 | Transaction identifiers follow the sequential contract | ✅ verified | `next_tx_id` format | `test_r010_tx_id_format` |
| R011 | Invalid numeric quantities are rejected | ✅ verified | `_parse_positive_int` | `test_r011_invalid_quantity` |
| R012 | Reconciliation matches transaction log | ✅ verified | `_cmd_rcn_check` | `test_r012_reconciliation` |

## Requirements Notation

Each rule is expressed in WHEN/SHALL form. Example (R001):

> WHEN an issue or transfer exceeds available stock, THE SYSTEM SHALL reject the operation without changing the inventory balance.

Full detail (preconditions, state changes, acceptance criteria, traceability) is served by `GET /api/rules` and rendered in the Soul Scanner screen.

## Coverage Chain

```
Legacy source → Rule (business_rules.py) → Kiro spec (.kiro/specs/*)
                    → Test (test_legacy_engine.py) → Scenario (fixtures/scenarios.json)
                    → Mutation coverage (mutation_lab.py M001–M007)
```

Rule-to-mutation mapping:
- R001 → M001
- R009 → M002, M003
- R005 → M004
- R007 → M005
- R006 → M006
- R012 → M007
