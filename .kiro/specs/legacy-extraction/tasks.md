# SPEC 01: Tasks — Legacy Business Rule Extraction

- [x] T1: Inspect legacy engine source and identify candidate rules R001–R012
- [x] T2: Execute each candidate rule against the actual legacy engine to confirm behaviour
- [x] T3: Create `backend/app/verification/business_rules.py` with full traceability fields
- [x] T4: Write `test_legacy_engine.py` with one test per rule (R001–R012)
- [x] T5: Expose `GET /api/rules` and `GET /api/rules/{id}` endpoints
- [x] T6: Build Soul Scanner frontend screen with rule browser and traceability panel
- [x] T7: Verify all 12 rules pass their tests (54 tests green)
- [x] T8: Document rule catalogue in docs/BUSINESS_RULES.md
