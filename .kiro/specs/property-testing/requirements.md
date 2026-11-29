# SPEC 04: Property-Based Testing

## Requirements

### Properties
- **PROPERTY A:** Accepted operations never produce negative inventory.
- **PROPERTY B:** Internal transfers conserve total inventory.
- **PROPERTY C:** Rejected operations preserve business state.
- **PROPERTY D:** Deterministic replay produces equivalent observable results.
- **PROPERTY E:** Duplicate transactions follow the documented idempotency contract (each gets a unique ID).
- **PROPERTY G:** Both engines agree on accept/reject outcomes for equivalent inputs.

### Acceptance Criteria
- WHEN properties run without mutations, ALL SHALL hold across ≥100 generated examples per property.
- WHEN M001 is active, PROPERTY A SHALL be falsifiable (Hypothesis finds a negative-quantity counterexample).
- WHEN a property fails, HYPOTHESIS SHALL shrink the failing case to a minimal reproduction.

### Honest Reporting
Property-based tests are bounded (100 examples by default) and are NOT exhaustive formal verification. Matching fingerprints prove serialized equivalence for the executed suite only.
