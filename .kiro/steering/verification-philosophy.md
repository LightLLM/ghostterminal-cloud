---
inclusion: always
---

# GhostTerminal — Verification Philosophy

## Core Principles

### Honesty
- Never fabricate test results, fingerprints, or mutation outcomes.
- Never weaken tests to make them pass.
- Never modify the legacy reference engine to conceal modern defects.
- Always report the denominator when citing mutation detection rates.

### Independence
- The modern engine must implement business logic independently.
- It must NOT call or import from the legacy engine.
- Shared data schemas (fixtures) are acceptable; shared business logic is not.

### Reproducibility
- Every divergence must be reproducible from a versioned fixture + scenario ID.
- Counterexamples must include exact reproduction steps.
- Report SHA-256 hashes cover actual execution data.

### Precision
- Matching fingerprints = matching serialized results for the executed suite.
- They do NOT prove universal equivalence.
- Property-based tests are bounded (100 examples) — not exhaustive verification.
- Mutation detection = the test suite caught this specific defect.
- Mutation non-detection = the suite did not catch it; it may still be harmful.

## What the differential engine compares
- Accepted vs rejected outcome (primary signal)
- Error category (insufficient_stock / invalid_item / invalid_location / invalid_quantity)
- Item quantity after operation
- Total inventory (transfer conservation)
- Item location after operation (detects lost transfers)
- Transaction-record count (counts only; IDs stay normalized)
- Reconciliation accepted count vs. legacy accepted transactions (R012)

## What it explicitly excludes (documented normalization)
- Exact transaction IDs (sequential counters differ between engines)
- Timestamps (wall-clock differs)
- Exact error message wording (style difference, not semantic difference)
- Whitespace and padding in legacy terminal output

## Mutation testing metrics
Always report:
- Total mutations defined: 7 (M001–M007)
- Valid executable mutations: (actual count after run)
- Detected: (count)
- Undetected: (count)
- Potentially equivalent: (flag M004 in single-location model)
