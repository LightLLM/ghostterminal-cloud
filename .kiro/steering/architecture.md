---
inclusion: always
---

# GhostTerminal — Architecture

## Logical Pipeline

```
LEGACY REFERENCE ENGINE  (backend/app/legacy/engine.py)
         |
         v
BUSINESS RULE EXTRACTION  (backend/app/verification/business_rules.py)
         |
         v
KIRO SPECIFICATIONS  (.kiro/specs/)
         |
         v
INDEPENDENT MODERN ENGINE  (backend/app/modern/engine.py)
         |
         v
DIFFERENTIAL VERIFICATION  (backend/app/verification/differential.py)
         |
         v
MUTATION LABORATORY  (backend/app/verification/mutation_lab.py)
         |
         v
VERIFICATION EVIDENCE REPORT  (/api/report/generate)
```

## Critical Design Constraints

1. **Legacy engine is frozen** — never modify `legacy/engine.py` to conceal modern defects.
2. **Modern engine is independent** — it must NOT import from `app.legacy`.
3. **Mutations affect real execution** — the mutation flags in `app.modern.engine._active_mutations` change actual code paths.
4. **Mutations are allowlisted** — only M001–M007 are permitted, validated at the API layer.
5. **Verification uses fresh state** — each scenario loads a fresh independent engine pair.
6. **Fingerprints are informational** — matching SHA-256 hashes prove serialized result equivalence for the executed suite only.

## State Isolation
- The demo legacy and modern engines (`_legacy_engine`, `_modern_engine` in `main.py`) are session-scoped.
- Verification scenarios use `DifferentialEngine`, which creates new engine instances per scenario.
- Mutations activated via API affect the global `_active_mutations` set in `app.modern.engine`.
- In a multi-user deployment, session isolation would require per-session engine instances.

## API Contract
- All mutation operations require IDs from the allowlist.
- No endpoint executes arbitrary Python or accesses the filesystem beyond the fixtures directory.
- Error responses use standard FastAPI HTTPException.
