# SPEC 01: Legacy Business Rule Extraction and Traceability

## Requirements

### 1. Rule Catalogue
**Requirement:** THE SYSTEM SHALL maintain a structured catalogue of business rules extracted from the PHANTOM-9000 legacy reference engine source code.

**Acceptance Criteria:**
- WHEN the Soul Scanner is opened, THE SYSTEM SHALL display at least 12 verified business rules.
- WHEN a rule is selected, THE SYSTEM SHALL display its source file, function, line reference, preconditions, expected result, and associated tests.
- WHEN a rule references a source location, THE REFERENCE SHALL point to actual code in `backend/app/legacy/engine.py`.

### 2. Source Traceability
**Requirement:** EVERY business rule SHALL be traceable to legacy source code, Kiro requirement, modern implementation, and verification test.

**Acceptance Criteria:**
- WHEN a rule ID (e.g. R001) is selected, THE SYSTEM SHALL show: legacy source location → requirement statement → associated test names → mutation coverage.
- WHERE a rule is ambiguous or untestable, THE RULE SHALL be marked as such (no invented requirements).

### 3. Rule Extraction Integrity
**Requirement:** THE SYSTEM SHALL NOT invent business requirements that are not enforced by the actual legacy code.

**Acceptance Criteria:**
- WHEN a candidate rule is validated, THE VALIDATION SHALL execute actual legacy operations proving the rule's effect.
- WHEN the legacy engine contains a defect, THE DEFECT SHALL be documented, not silently fixed.

## User Stories

1. As a modernization engineer, I want to see which business rules exist in the legacy system so that I can verify my rewrite preserves them.
2. As an auditor, I want rule-to-source traceability so that I can trust the extracted catalogue reflects the real system.
3. As a hackathon judge, I want to see the rule-to-test-to-mutation chain so that I can evaluate the depth of the verification approach.
