# SPEC 03: Differential Behavioural Verification

## Requirements

### 1. Independent Engine Pair
**Requirement:** FOR EACH verification run, THE SYSTEM SHALL create independent, identically-initialized instances of both engines from a versioned fixture.

**Acceptance Criteria:**
- WHEN a scenario runs, EACH engine SHALL load the same fixture data independently.
- WHEN the modern engine is mutated, THE LEGACY ENGINE SHALL be unaffected.

### 2. Outcome Comparison
**Requirement:** THE SYSTEM SHALL compare the accepted/rejected outcome, error category, and resulting item quantity for every operation in every scenario.

**Acceptance Criteria:**
- WHEN both engines produce the same accept/reject decision AND the same error category AND the same quantity, THE SCENARIO SHALL be marked as matched.
- WHEN any of these differ, THE SCENARIO SHALL be marked as diverged with the first divergent operation identified.

### 3. Scenario Suite
**Requirement:** THE SYSTEM SHALL provide at least 25 curated scenarios covering normal, boundary, invalid, and multi-operation cases.

**Acceptance Criteria:**
- WHEN no mutations are active, ALL 25 scenarios SHALL match.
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
