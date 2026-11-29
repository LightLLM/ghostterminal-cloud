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
| M004 | Credit transfer destination without debiting source | R005 | Conservation defect | S014 (limited — see below) |
| M005 | Modify state after rejection | R007 | Rejected issue silently decrements by 1 | S003, S013, S017 |
| M006 | Disable duplicate transaction protection | R006 | Consecutive duplicates not recorded | S020 |
| M007 | Exclude transaction from reconciliation | R012 | Accepted count underreported | S019 |

## How Detection Works

1. User activates a mutation (API validates against the allowlist M001–M007)
2. User runs verification on the mutation's detected_by scenarios
3. The differential engine executes both engines on identical fresh state
4. The mutated modern engine produces different behaviour
5. Divergence is recorded; counterexample generated with reproduction steps

The verification engine **never inspects mutation metadata** — detection is purely observational, from actual execution output.

## Actual Measured Results (2026-11-24, backend test run)

- Total defined mutations: 7
- Valid executable mutations: 7
- Detected by the 25-scenario suite: 5 (M001, M002, M003, M005, M007)
- Undetected by scenario suite: 2 (M004, M006)
  - M004: the single-location inventory model conserves quantity by construction; the defect is in location tracking, which quantity comparison does not observe. Flagged as **potentially equivalent** in the current model.
  - M006: consecutive duplicate operations still produce the same final state; only the transaction log length differs, which the scenario suite does not compare. Detected by `test_r006_duplicate_transactions` at the unit level.

## Safety

- Mutation IDs are allowlisted; the API rejects any other ID with HTTP 400
- No arbitrary code execution — mutations are named code-path flags, not dynamic code
- "Clear mutations" restores normal behaviour immediately
- Mutations affect only the in-process demo engines; each verification scenario creates fresh independent instances
