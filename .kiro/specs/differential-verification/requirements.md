# SPEC 03: Differential Behavioural Verification

## Requirements

### 1. Independent Engine Pair
**Requirement:** FOR EACH verification run, THE SYSTEM SHALL create independent, identically-initialized instances of both engines from a versioned fixture.

**Acceptance Criteria:**
- WHEN a scenario runs, EACH engine SHALL load the same fixture data independently.
- WHEN the modern engine is mutated, THE LEGACY ENGINE SHALL be unaffected.

### 2. Outcome Comparison
**Requirement:** THE SYSTEM SHALL compare the accepted/rejected outcome, error category, resulting item quantity, resulting item location, and transaction-record count for every operation in every scenario.

**Acceptance Criteria:**
- WHEN both engines produce the same accept/reject decision AND the same error category AND the same quantity, THE SCENARIO SHALL be marked as matched.
- WHEN any of these differ, THE SCENARIO SHALL be marked as diverged with the first divergent operation identified.

### 3. Scenario Suite
**Requirement:** THE SYSTEM SHALL provide at least 26 curated scenarios covering normal, boundary, invalid, duplicate, and multi-operation cases.

**Acceptance Criteria:**
- WHEN no mutations are active, ALL 26 scenarios SHALL match.
- WHEN M001 is active, scenario S003 SHALL diverge.
- WHEN M002 is active, scenario S002 SHALL diverge.

### 4. Behavioural Fingerprints
**Requirement:** THE SYSTEM SHALL generate SHA-256 fingerprints of engine state for the executed scenario suite.

**Acceptance Criteria:**
- WHEN both engines start from identical fixture data with no operations, THEIR FINGERPRINTS SHALL match.
- WHEN fingerprints are displayed, THE SYSTEM SHALL prominently note they prove serialized result equivalence for the executed suite only, not universal equivalence.

### 5. Counterexamples
**Requirement:** WHEN a divergence is detected, THE SYSTEM SHALL generate a human-readable counterexample showing the initial state, divergent operation, both results, and business consequence.

**Acceptance Criteria:**
- WHEN a counterexample is displayed, IT SHALL include: scenario ID, divergent command, legacy result, modern result, violated rule, reproduction steps, and business impact.
- Reproduction steps SHALL be sufficient to reproduce the divergence from scratch.

### 6. Complete Mutation Coverage (revision 2)
**Requirement:** EVERY controlled mutation (M001–M007) SHALL be detected by at least one scenario of the differential suite through observed execution, never by inspecting mutation metadata.

**Acceptance Criteria:**
- WHEN M004 is active, scenario S014 SHALL diverge on item location.
- WHEN M006 is active, scenario S026 (two consecutive identical receives) SHALL diverge on transaction-record count.
- WHEN a scenario executes `RCN CHECK` and the modern engine's reported accepted count differs from the legacy engine's actual accepted count, THE SCENARIO SHALL record an invariant violation and diverge (detects M007).
- WHEN the modern engine rejects a request at validation time, IT SHALL still record a rejection transaction, so transaction counts remain comparable with the legacy engine (R011 parity).
- Transaction IDs SHALL remain normalized away; only counts are compared.

### 7. Shared-Deployment Isolation (revision 2)
**Requirement:** WHEN several visitors use one public deployment, THE SYSTEM SHALL isolate each visitor's interactive engines and active mutations.

**Acceptance Criteria:**
- WHEN visitor A activates a mutation, visitor B's verification SHALL report no active mutations and no divergence.
- WHEN a request carries no valid `X-Session-Id`, THE SYSTEM SHALL use a single default session (backwards compatible for CLI and tests).
- THE NUMBER of retained sessions SHALL be bounded (LRU eviction).
