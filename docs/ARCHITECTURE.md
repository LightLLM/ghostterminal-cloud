# GhostTerminal Architecture

## Overview

GhostTerminal is a software modernization and behavioural verification platform. It resurrects a simulated 1988-era industrial inventory terminal (PHANTOM-9000) and proves — through actual differential execution — that an independently modernized implementation preserves the original system's business behaviour.

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React/TS)                       │
│  Chamber · Ghost · Soul Scanner · Lab · Mirror · Hunter · Report │
└──────────────────────────────┬──────────────────────────────────┘
                               │ REST (JSON)
┌──────────────────────────────▼──────────────────────────────────┐
│                     BACKEND (FastAPI + Pydantic)                 │
│                                                                  │
│  ┌────────────────┐   ┌────────────────┐   ┌────────────────┐  │
│  │ LEGACY ENGINE  │   │ MODERN ENGINE   │   │ MUTATION LAB   │  │
│  │ (frozen ref)   │   │ (independent)   │   │ M001–M007      │  │  │
│  └───────┬────────┘   └───────┬────────┘   └───────┬────────┘  │
│          │                    │                    │             │
│          └─────────┬──────────┴────────────────────┘           │
│                    ▼                                              │
│         ┌─────────────────────┐    ┌──────────────────────┐     │
│         │ DIFFERENTIAL VERIFY │    │ COUNTEREXAMPLE GEN  │     │
│         │ 25 scenarios        │───▶│ deterministic        │     │
│         │ fingerprints SHA256 │    │ templates            │     │
│         └──────────┬──────────┘    └──────────────────────┘     │
│                    ▼                                              │
│         ┌─────────────────────┐                                  │
│         │ EVIDENCE REPORT     │  JSON + SHA-256                  │
│         └─────────────────────┘                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Components

### Legacy Reference Engine (`backend/app/legacy/`)
- Simulates the PHANTOM-9000 industrial inventory terminal (ACME Manufacturing, Plant 3)
- String-command interface: `INV RECV <item> <qty> <loc>` etc.
- Fixed-width record rendering, green-screen style output
- 12 enforced business rules (R001–R012)
- **Frozen baseline** — never modified to conceal modern defects

### Modern Engine (`backend/app/modern/`)
- Independent implementation of the same 12 business rules
- Pydantic typed request/response models
- No imports from the legacy module
- Mutation hooks (`_active_mutations` set) that change real code paths

### Differential Engine (`backend/app/verification/differential.py`)
- Creates fresh, identically-initialized engine pairs per scenario
- Translates legacy commands to modern requests
- Compares: accept/reject outcome, error category, item quantity
- Checks invariants: no negative stock, transfer conservation
- Generates SHA-256 behavioural fingerprints of canonical state

### Mutation Lab (`backend/app/verification/mutation_lab.py`)
- 7 allowlisted mutations (M001–M007)
- Each mutation modifies actual execution in the modern engine
- The legacy engine is never affected

### Counterexample Engine (`backend/app/verification/counterexample.py`)
- Deterministic templates — no runtime LLM
- Emits: scenario, divergent op, both results, violated rule, reproduction steps, business impact

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Health + active mutations |
| `/api/legacy/command` | POST | Execute PHANTOM-9000 command |
| `/api/legacy/items` | GET | Legacy inventory state |
| `/api/modern/receive/issue/transfer/adjust` | POST | Modern operations |
| `/api/modern/items, transactions, reconcile` | GET | Modern queries |
| `/api/verify/run` | POST | Differential verification (all or selected scenarios) |
| `/api/verify/scenarios` | GET | Scenario suite listing |
| `/api/mutations/list, activate, deactivate, clear` | GET/POST | Mutation control (allowlisted) |
| `/api/rules` | GET | Business rule catalogue |
| `/api/report/generate` | POST | Evidence report (JSON + SHA-256) |

## Design Constraints

1. **Legacy immutability** — the reference engine is the oracle; changes require documented justification
2. **Modern independence** — no shared business logic between engines
3. **Mutation allowlisting** — only M001–M007, validated at API layer; no arbitrary code execution
4. **Fresh state per scenario** — verification never reuses engine state
5. **Honest fingerprints** — matching hashes prove serialized result equivalence for the executed suite only

## Technology Stack

- **Backend:** Python 3.11, FastAPI 0.115, Pydantic v2, Hypothesis, Pytest
- **Frontend:** React 18, TypeScript strict, Vite 5, custom design system
- **Verification:** deterministic replay, differential testing, property-based testing, controlled mutation testing
- **Data:** versioned JSON fixtures (15 items, 25 scenarios)
