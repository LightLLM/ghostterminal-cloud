# GhostTerminal

**Bring dead software back to life. Prove its soul survived.**

[![Kiroween 2026](https://img.shields.io/badge/Kiroween-2026-8B5CF6)](https://kiroween.devpost.com)
[![Category: Resurrection](https://img.shields.io/badge/Category-Resurrection-4ADE80)](https://kiroween.devpost.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

GhostTerminal is a software modernization and behavioural verification platform. It resurrects a simulated 1988-era industrial inventory terminal (PHANTOM-9000) and verifies — through actual differential execution — that an independently modernized implementation preserves every critical business rule.

---

## The Problem

Organizations replacing legacy software routinely lose undocumented business rules in the process. The modern rewrite *looks* correct — until production reveals inventory going negative, reconciliation gaps accumulating, or shipments promised on stock that doesn't exist.

## The Solution

GhostTerminal provides an interactive, end-to-end workflow:

```
Legacy Terminal  →  Soul Scanner  →  Modern Engine  →  Differential Verification
       ↓                 ↓                  ↓                     ↓
  PHANTOM-9000      12 business        Independent          25 scenarios,
  green-screen       rules with         Pydantic            fingerprints,
   terminal         traceability        engine              counterexamples
                                            ↓
                                   Ghost Hunter
                                   7 mutations,
                                 real detection,
                                  evidence report
```

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check: http://localhost:8000/health

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

### Run Tests

```bash
cd backend
pytest -v
```

Expected: 63 tests, all passing.

### Production Build

```bash
cd frontend
npm run build
```

---

## Screens

| Screen | Description |
|---|---|
| ☠ Resurrection Chamber | Entry, guided 90-second demo, system status |
| 👻 The Ghost | PHANTOM-9000 green-screen terminal with command history |
| 🔍 Soul Scanner | Business rule catalogue with source-to-test traceability |
| ⚗ Resurrection Lab | Modern inventory engine with typed operations |
| 🪞 Mirror World | Side-by-side differential verification with counterexamples |
| 🎯 Ghost Hunter | Controlled mutation injection and regression detection |
| 📋 Verification Report | Evidence export (JSON + SHA-256) |

---

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Key design constraints:**
- The legacy engine is **frozen** — never modified to conceal modern defects
- The modern engine **does not import** from the legacy module
- Mutations affect **real execution**, never metadata
- Mutation IDs are **allowlisted** (M001–M007 only)
- Verification uses **fresh state** per scenario
- Fingerprints prove serialized result equivalence for the executed suite — **not universal equivalence**

---

## Business Rules

12 rules extracted from the PHANTOM-9000 source, each traceable to source function, test, and Kiro requirement:

| Rule | Title |
|---|---|
| R001 | Inventory cannot become negative |
| R002 | Unknown inventory items are rejected |
| R003 | Transfer quantities must not exceed available stock |
| R004 | Invalid locations are rejected |
| R005 | Internal transfers conserve total inventory |
| R006 | Duplicate transactions are independently recorded |
| R007 | Rejected transactions preserve business state |
| R008 | Receiving inventory increases stock correctly |
| R009 | Issuing inventory decreases stock correctly |
| R010 | Transaction identifiers follow the sequential contract |
| R011 | Invalid numeric quantities are rejected |
| R012 | Reconciliation matches transaction log |

---

## Reproduce Verification

```bash
cd backend
python -c "
import json
from app.verification.differential import DifferentialEngine

with open('fixtures/inventory_baseline.json') as f:
    data = json.load(f)
with open('fixtures/scenarios.json') as f:
    suite = json.load(f)

engine = DifferentialEngine(data['items'], data['version'])
report = engine.run_scenarios(suite['scenarios'])
print(f'Total: {report.total_scenarios}, Matched: {report.matched_scenarios}, Diverged: {report.diverged_scenarios}')
"
```

Expected output: `Total: 25, Matched: 25, Diverged: 0`

---

## How Kiro Was Used

GhostTerminal was built entirely using Kiro:
- **7 spec groups** (requirements → design → tasks)
- **5 steering files** (architecture, tech, verification philosophy, coding standards, product vision)
- **4 agent hooks** (guard legacy baseline, run differential on modern change, run mutation tests on verification change, collect failure evidence)
- **Autonomous implementation** of both engines, all tests, frontend, and documentation

See [docs/KIRO_USAGE.md](docs/KIRO_USAGE.md) for the full audit trail.

---

## What It Demonstrates

✅ Legacy terminal genuinely works (PHANTOM-9000 commands)
✅ Modern engine independently implements the same rules
✅ Identical transactions execute on both engines
✅ 25/25 scenarios match without mutations
✅ Business rules traceable from source → requirement → test → mutation
✅ 7 controlled mutations change real modern-engine behaviour
✅ Differential verification detects M001/M002/M003/M005/M007
✅ Counterexamples include reproduction steps and business impact
✅ Reports export as SHA-256-signed JSON

## What It Does NOT Claim

- Matching fingerprints are not formal equivalence proofs
- Property-based tests (100 examples) are not exhaustive verification
- No connection to real industrial equipment or customer data
- M004 and M006 have partial detection gaps (documented)

---

## Documentation

| Document | Purpose |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design and component overview |
| [BUSINESS_RULES.md](docs/BUSINESS_RULES.md) | Full rule catalogue |
| [VERIFICATION_CONTRACT.md](docs/VERIFICATION_CONTRACT.md) | What is compared, what is excluded |
| [MUTATION_LAB.md](docs/MUTATION_LAB.md) | Mutation specs and detection results |
| [KIRO_USAGE.md](docs/KIRO_USAGE.md) | Genuine Kiro usage evidence |
| [SECURITY.md](docs/SECURITY.md) | Security model and controls |
| [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Honest technical gaps |
| [COMPETITION_COMPLIANCE.md](docs/COMPETITION_COMPLIANCE.md) | Kiroween 2026 requirements |
| [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | Video recording guide |

---

## License

MIT — see [LICENSE](LICENSE).

Built with [Kiro](https://kiro.dev) for [Kiroween 2026](https://kiroween.devpost.com).
