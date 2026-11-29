# SPEC 02: Independent Modern Implementation

## Requirements

### 1. Typed Models
**Requirement:** THE MODERN ENGINE SHALL use Pydantic models for all request and response shapes.

**Acceptance Criteria:**
- WHEN an invalid request is submitted (e.g. quantity ≤ 0), THE SYSTEM SHALL reject it at the boundary without engine involvement.
- WHEN a valid request executes, THE RESPONSE SHALL be a structured `OperationResult` with success, message, and quantity fields.

### 2. Independence
**Requirement:** THE MODERN ENGINE SHALL NOT import or call the legacy engine.

**Acceptance Criteria:**
- WHEN `app.modern.engine` is inspected, IT SHALL contain no reference to `app.legacy`.
- WHEN a mutation is active, ONLY the modern engine's behavior changes.

### 3. Business Rule Parity
**Requirement:** THE MODERN ENGINE SHALL enforce the same 12 business rules as the legacy engine (R001–R012).

**Acceptance Criteria:**
- WHEN the 25-scenario suite runs without mutations, ALL scenarios SHALL match (verified by test_all_scenarios_match).
- WHEN property-based tests generate random operations, BOTH engines SHALL agree on accept/reject outcomes (Property G).
