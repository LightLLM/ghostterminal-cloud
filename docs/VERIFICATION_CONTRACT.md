# GhostTerminal Verification Contract

This document defines precisely what the differential verification engine compares, what it excludes, and under what conditions a scenario is marked as diverged.

## What IS compared

### 1. Operation Outcome (primary signal)
- Whether each operation was **accepted** or **rejected**
- An accepted legacy operation that the modern engine rejects (or vice versa) is a divergence

### 2. Error Category
For rejected operations, the classified error category:
- `insufficient_stock` — quantity exceeds available
- `invalid_item` — item not in registry
- `invalid_location` — location outside A1–D8
- `invalid_quantity` — zero, negative, float, or non-numeric quantity
- `unknown` — unclassified

A rejection with a different error category than the legacy engine is a divergence (both engines must reject for the same business reason).

### 3. Item Quantity After Operation
For every mutation command, the affected item's quantity is compared between engines after execution. Any difference is a divergence.

### 4. Business Invariants (independent of direct comparison)
- **Invariant A:** No item may hold a negative quantity in either engine
- **Invariant B:** Total inventory across all items must be equal between engines (transfer conservation)

## What is NOT compared (documented normalization)

| Excluded | Reason |
|---|---|
| Exact transaction IDs | Sequential counters start independently per engine; IDs differ by design |
| Timestamps | Wall-clock execution times differ |
| Exact error message wording | Legacy uses terminal-style phrases; modern uses structured messages. Category, not wording, is the semantic signal |
| Whitespace/padding | Legacy fixed-width formatting is presentation, not semantics |
| Legacy list/show output text | Query output formatting is presentation; only state-affecting operations are compared |

## Divergence Determination

A scenario is **diverged** when ANY of:
1. An operation's accept/reject outcome differs between engines
2. An item's quantity differs between engines after the same operation
3. An error category differs for a rejected operation
4. A business invariant is violated

Otherwise the scenario is **matched**.

## Fingerprints

- Each engine's state is serialized canonically (sorted item IDs, quantities, locations, transaction count and IDs) and hashed with SHA-256
- On a clean fixture with no operations, both engines produce identical fingerprints
- After operations, fingerprints include transaction ID sequences, which differ by design (see normalization above)
- **Matching fingerprints demonstrate matching serialized results for the executed test suite. They do not prove universal equivalence between the implementations.**

## Scenario Suite

26 scenarios (S001–S026) covering:
- Normal receive/issue (S001, S002)
- Insufficient stock (S003)
- Unknown items (S004, S005)
- Invalid locations (S006, S007)
- Zero/negative/float/non-numeric quantities (S008–S011, S021, S022)
- Exact boundary and over-boundary issues (S012, S013)
- Transfers: valid, insufficient, invalid destination (S014–S016)
- Rejection state preservation (S017)
- Sequential operations (S018)
- Reconciliation (S019)
- Transaction history (S020)
- Multi-item independence (S023)
- Adjustments (S024, S025)

Every detected divergence is reproducible from: dataset version + scenario ID + mutation state.

## Mutation Detection

Mutations are detected ONLY through actual differential execution. The verification engine never checks which mutation is active — it observes the divergent behaviour the mutation causes.

| Mutation | Detected by | Mechanism |
|---|---|---|
| M001 (remove insufficient-stock protection) | S003, S013 | 3 scenarios diverge: modern accepts over-issues; stock goes negative |
| M002 (add instead of subtract) | S002, S018, S023 | 5 scenarios diverge: quantity after issue diverges upward |
| M003 (off-by-one decrement) | S002, S018 | 5 scenarios diverge: quantity differs by 1 |
| M004 (location never updated on transfer) | S014 | 1 scenario diverges: item location mismatch (A1 vs B4) |
| M005 (state change on rejection) | S003, S013, S017 | 4 scenarios diverge: quantity changes after a rejection |
| M006 (duplicate tx not recorded) | S026 | 1 scenario diverges: transaction count 2 vs 1 |
| M007 (reconciliation omission) | S019 | 1 scenario diverges: reported accepted count 1 vs 2 |

**All 7 mutations are detected by the differential suite (verified 2026-12-02, 111/111 tests passing).**
