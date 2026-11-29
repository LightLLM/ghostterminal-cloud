# SPEC 05: Controlled Mutation Laboratory

## Requirements

### 1. Allowlisted Mutations
**Requirement:** THE SYSTEM SHALL provide exactly 7 controlled mutations (M001–M007), each affecting real execution paths in the modern engine only.

**Acceptance Criteria:**
- WHEN a mutation ID outside M001–M007 is submitted via API, THE SYSTEM SHALL reject it with HTTP 400.
- WHEN a mutation is activated, IT SHALL change actual code execution (not metadata).
- WHEN a mutation is activated, THE LEGACY ENGINE SHALL be unaffected.

### 2. Real Detection
**Requirement:** THE SYSTEM SHALL detect mutations through actual differential verification, not by checking which mutation is active.

**Acceptance Criteria:**
- WHEN M001 is active and S003 runs, THE DIVERGENCE SHALL be detected because the modern engine actually accepts an over-issue.
- WHEN M002 is active and S002 runs, THE DIVERGENCE SHALL be detected because the quantity after issue differs.
- WHEN M005 is active and S017 runs, THE DIVERGENCE SHALL be detected because state changes after rejection.

### 3. Mutation Isolation
**Requirement:** MUTATIONS SHALL be isolated to the current API session and SHALL NOT affect independent verification scenarios.

**Acceptance Criteria:**
- WHEN mutations are cleared, ALL subsequent operations SHALL behave correctly.
- WHEN verification runs with mutations active, THE REPORT SHALL list which mutations were active.

### 4. Mutation Restoration
**Requirement:** THE USER SHALL be able to deactivate individual mutations or clear all mutations via the Ghost Hunter screen.

**Acceptance Criteria:**
- WHEN "Restore All" is clicked, ALL active mutations SHALL be deactivated.
- WHEN a mutation is deactivated, THE NEXT VERIFICATION RUN SHALL show no divergence (assuming no other mutations active).
