# SPEC 03: Tasks — Differential Verification

- [x] T1: Create DifferentialEngine with fresh engine pair per scenario
- [x] T2: Implement command-to-modern-request translator
- [x] T3: Implement outcome normalization (accept/reject + error category)
- [x] T4: Implement quantity comparison for affected items
- [x] T5: Implement invariant checks (no negative stock, transfer conservation)
- [x] T6: Create 25-scenario suite covering all rule categories (extended to 26 in T14)
- [x] T7: Implement behavioural fingerprints (SHA-256 of canonical state)
- [x] T8: Implement counterexample generation with deterministic templates
- [x] T9: Expose /api/verify/run and /api/verify/scenarios
- [x] T10: Build Mirror World frontend with side-by-side scenario browser
- [x] T11: All 25 scenarios pass without mutations (test_all_scenarios_match)
- [x] T12: M001/M002/M005 detection verified (tests green)

## Revision 2 — close detection gaps found in the full-suite audit

- [x] T13: Compare affected item location after every operation (detects M004)
- [x] T14: Add scenario S026 — two consecutive identical receives
- [x] T15: Compare transaction-record counts, IDs still normalized (detects M006)
- [x] T16: Compare RCN CHECK accepted count against legacy accepted transactions (detects M007)
- [x] T17: Record rejection transaction on modern validation failure (R011 parity)
- [x] T18: Tests: every mutation M001–M007 diverges on ≥1 scenario; clean suite 26/26
- [x] T19: Per-visitor session isolation (`X-Session-Id`, ContextVar-scoped mutation set, LRU-bounded)
- [x] T20: Tests W11: mutation and terminal state never leak between sessions
