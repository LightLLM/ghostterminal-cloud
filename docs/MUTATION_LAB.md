# Ghost Hunter — Mutation Laboratory

## Purpose

The mutation laboratory proves that GhostTerminal's verification actually detects regressions. Each mutation injects a controlled defect into the modern engine's real execution path, then differential verification observes the resulting divergence.

**Mutations never affect the legacy reference engine.** The legacy engine is the immutable oracle.

## Mutations

| ID | Name | Affected Rule | Effect | Detected By |
|---|---|---|---|---|
| M001 | Remove insufficient-stock protection | R001 | Over-issue accepted; stock goes negative | S003, S012, S013 |
| M002 | Reverse quantity validation | R009 | Issue adds instead of subtracts | S002, S018, S023 |
| M003 | Off-by-one decrement | R009 | One unit never deducted per issue | S002, S018 |
| M004 | Location never updated on transfer | R005 | Source bay never released; location diverges | S014 |
| M005 | Modify state after rejection | R007 | Rejected issue silently decrements by 1 | S003, S013, S017 |
| M006 | Disable duplicate transaction protection | R006 | Consecutive duplicates not recorded | S026 |
| M007 | Exclude transaction from reconciliation | R012 | Accepted count underreported | S019 |

## How Detection Works

1. User activates a mutation (API validates against the allowlist M001–M007)
2. User runs verification on the mutation's detected_by scenarios
3. The differential engine executes both engines on identical fresh state
4. The mutated modern engine produces different behaviour
5. Divergence is recorded; counterexample generated with reproduction steps

The verification engine **never inspects mutation metadata** — detection is purely observational, from actual execution output.

## Actual Measured Results (2026-12-02, verified by automated test run)

- Total defined mutations: 7
- Valid executable mutations: 7
- **Detected by the 26-scenario differential suite: 7 of 7**
- Undetected: 0

Per-mutation divergent scenario counts (full-suite run with only that mutation active):
- M001 → 3 divergent scenarios
- M002 → 5 divergent scenarios
- M003 → 5 divergent scenarios
- M004 → 1 divergent scenario
- M005 → 4 divergent scenarios
- M006 → 1 divergent scenario
- M007 → 1 divergent scenario

### How the previously-undetected mutations were closed

During the full test audit (2026-12-02), two gaps were fixed by strengthening the differential engine rather than by weakening anything:

1. **M004** was a no-op in the single-location model. It now genuinely breaks location tracking (the transfer never updates the item's location), and the differential engine now compares the affected item's location after every operation.
2. **M006** (duplicate transactions not recorded) is now detected because the differential engine compares transaction record counts (counts, not IDs — IDs remain normalized away) after every operation, and scenario S026 executes two consecutive identical receives.
3. **M007** (reconciliation omission) is now detected because the differential engine compares the modern engine's reported accepted-transaction count against the legacy engine's actual accepted count whenever a scenario runs RCN CHECK (R012).

The modern engine now also records a rejection transaction on request-validation failures (invalid quantities), matching the legacy engine's R011 contract, so transaction counts stay comparable across all 26 scenarios.

## Safety

- Mutation IDs are allowlisted; the API rejects any other ID with HTTP 400
- No arbitrary code execution — mutations are named code-path flags, not dynamic code
- "Clear mutations" restores normal behaviour immediately
- Mutations affect only the in-process demo engines; each verification scenario creates fresh independent instances
