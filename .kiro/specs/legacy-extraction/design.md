# SPEC 01: Design — Business Rule Extraction

## Approach
Rules are extracted by static inspection of `backend/app/legacy/engine.py`, then validated by executing actual legacy operations. Each rule is a Python dataclass in `business_rules.py` with all traceability fields.

## Data Model
```
BusinessRule:
  rule_id: "R001"
  title, requirement (WHEN/SHALL notation)
  source_file, source_function, source_lines
  preconditions[], expected_result, failure_behaviour
  state_changes[], acceptance_criteria
  associated_tests[], associated_spec
  review_status: verified | unverified | ambiguous
```

## Validation Method
Each rule's acceptance_criteria is expressed as an executable legacy command sequence. The test suite (`test_legacy_engine.py`) executes these sequences and asserts the documented outcome. A rule is `verified` only when its test passes against actual legacy execution.

## API
- `GET /api/rules` — full catalogue
- `GET /api/rules/{id}` — single rule with all traceability

## Frontend
Soul Scanner screen renders the catalogue as a two-pane browser: rule list (left) and traceability detail (right), with status colors: verified=green, unverified=amber.
