# SPEC 06: Verification Evidence and Reproducibility

## Requirements

### 1. Machine-Readable Reports
**Requirement:** THE SYSTEM SHALL generate downloadable JSON verification reports from actual execution.

**Acceptance Criteria:**
- WHEN /api/report/generate is called, THE RESPONSE SHALL include: report ID, timestamp, app/dataset/suite versions, active mutations, scenario counts, fingerprints, SHA-256, rules count, and known limitations.
- WHEN a report is downloaded, IT SHALL be valid JSON parseable by standard tools.

### 2. Integrity
**Requirement:** EACH report SHALL carry a SHA-256 hash of its execution data.

**Acceptance Criteria:**
- WHEN the same verification runs twice with the same inputs, THE REPORT DATA SHALL be identical (deterministic).

### 3. Reproducibility
**Requirement:** ANY reported divergence SHALL be reproducible from the repository.

**Acceptance Criteria:**
- WHEN the reproduction steps in a counterexample are followed, THE SAME DIVERGENCE SHALL occur.
- Reproduction requires only: repo, Python 3.11+, installed dependencies, and the documented command.

### 4. Honest Limitations
**Requirement:** EVERY report SHALL list known limitations.

**Acceptance Criteria:**
- Reports SHALL state that fingerprints do not prove universal equivalence.
- Reports SHALL state that property-based tests are bounded.
- Reports SHALL NOT claim formal safety, regulatory, or compliance certification.
