# GhostTerminal

**Bring dead software back to life. Prove its soul survived.**

[![Kiroween 2026](https://img.shields.io/badge/Kiroween-2026-8B5CF6)](https://kiroween.devpost.com)
[![Category: Resurrection](https://img.shields.io/badge/Category-Resurrection-4ADE80)](https://kiroween.devpost.com)
[![Tests: 111/111](https://img.shields.io/badge/tests-111%2F111-brightgreen)](backend/tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

GhostTerminal is a software modernization and behavioural verification platform. It resurrects a simulated 1988-era industrial inventory terminal (the **PHANTOM-9000**) and verifies — through actual differential execution — that an independently modernized implementation preserves every critical business rule.

---

## The Problem

Organizations replacing legacy software routinely lose undocumented business rules in the process. The modern rewrite *looks* correct — until production reveals inventory going negative, reconciliation gaps accumulating, or shipments promised on stock that doesn't exist.

## The Solution

GhostTerminal provides an interactive, end-to-end workflow:

```
PHANTOM-9000          Soul Scanner          Modern Engine        Mirror World
(legacy terminal)  →  (12 extracted   →     (independent     →   (26 differential
 green-screen          business rules         Pydantic v2          scenarios,
 terminal)             w/ traceability)        engine)              fingerprints)
                                                                      |
                          Evidence Report  ←  Ghost Hunter  ←────────┘
                          (JSON + SHA-256)    (7 controlled mutations,
                                              real divergence detection)
```

---

## Quick Start

### Prerequisites

- **Python 3.11+** (check: `python --version`)
- **Node.js 20+** (check: `node --version`)
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/LightLLM/ghostterminal-cloud.git
cd ghostterminal-cloud
```

### 2. Start the Backend

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
.venv\Scripts\uvicorn app.main:app --reload --port 8001
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

Verify the backend is up:
```bash
curl http://localhost:8001/health
# {"status":"ok","version":"1.0.0","fixture_version":"1.0.0","active_mutations":[]}
```

Interactive API docs: http://localhost:8001/docs

### 3. Start the Frontend

**In a new terminal:**
```bash
cd frontend
npm install
npm run dev
```

Open: **http://localhost:5173**

The Vite dev server proxies `/api` and `/health` to the backend on port 8001 (see `frontend/vite.config.ts`).

### 4. Run the Test Suite

```bash
cd backend
pytest -v
```

**Expected result: 111 passed.**

| Suite | File | Tests |
|---|---|---|
| API workflows (end-to-end) | `tests/test_api_workflows.py` | 39 |
| Legacy engine rules (R001–R012) | `tests/test_legacy_engine.py` | 36 |
| Differential verification | `tests/test_differential.py` | 12 |
| Mutation laboratory | `tests/test_mutation_lab.py` | 15 |
| Property-based (Hypothesis) | `tests/test_property_based.py` | 9 |

### 5. Reproduce the Verification Result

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

**Expected output:** `Total: 26, Matched: 26, Diverged: 0`

### 6. Reproduce a Mutation Detection

```bash
cd backend
pytest tests/test_differential.py::test_mutation_m001_causes_divergence tests/test_mutation_lab.py::test_m001_allows_negative_stock -v
```

These tests activate M001 (remove insufficient-stock protection), prove the modern engine accepts an over-issue, and prove the differential suite detects the divergence — then deactivate the mutation.

### 7. Production Build (Frontend)

```bash
cd frontend
npm run build   # TypeScript strict + Vite production build
```

---

## The 90-Second Demo (What You'll See)

1. **☠ Resurrection Chamber** — the problem, the guided 7-step tour
2. **👻 The Ghost** — the PHANTOM-9000 green-screen terminal. Try `INV ISSU BOLT-M12 9999 A1` — rejected with *INSUFFICIENT STOCK* (rule R001)
3. **🔍 Soul Scanner** — 12 business rules, each traced to legacy source function, Kiro requirement, and test
4. **⚗ Resurrection Lab** — the modern engine; the same over-issue is correctly rejected
5. **🪞 Mirror World** — run differential verification: 26/26 scenarios match, fingerprints match
6. **🎯 Ghost Hunter** — activate mutation **M001**, verify: the divergence is detected, with a counterexample showing initial state, both results, violated rule, business impact, and reproduction steps. Restore, verify again: 26/26.
7. **📋 Verification Report** — generate and download the JSON evidence report with SHA-256 hash

---

## What's in the Repository

```
backend/
  app/legacy/            PHANTOM-9000 reference engine (FROZEN — the oracle)
  app/modern/            Independent modern engine (Pydantic v2)
  app/verification/      Differential engine, mutation lab, rules, counterexamples
  fixtures/              15-item inventory dataset, 26-scenario suite
  tests/                 111 tests (5 suites)
frontend/
  src/components/        7 screens (Chamber, Ghost, Scanner, Lab, Mirror, Hunter, Report)
  src/api/               Typed API client
.kiro/
  specs/                 7 spec groups (requirements/design/tasks)
  steering/              5 steering files
  hooks/                 4 agent hooks
docs/                    12 documentation files
.github/workflows/       CI (tests, typecheck, build, verification gate)
```

---

## Business Rules (R001–R012)

| Rule | Title | Test |
|---|---|---|
| R001 | Inventory cannot become negative | `test_r001_insufficient_stock` |
| R002 | Unknown inventory items are rejected | `test_r002_unknown_item` |
| R003 | Transfer quantities must not exceed stock | `test_r003_transfer_insufficient` |
| R004 | Invalid locations are rejected | `test_r004_invalid_location` |
| R005 | Internal transfers conserve inventory | `test_r005_transfer_conserves` |
| R006 | Duplicate transactions get unique IDs | `test_r006_duplicate_transactions` |
| R007 | Rejected transactions preserve state | `test_r007_rejection_preserves_state` |
| R008 | Receiving increases stock correctly | `test_r008_receive_increases` |
| R009 | Issuing decreases stock correctly | `test_r009_issue_decreases` |
| R010 | Transaction IDs follow the sequential contract | `test_r010_tx_id_format` |
| R011 | Invalid numeric quantities are rejected | `test_r011_invalid_quantity` |
| R012 | Reconciliation matches the transaction log | `test_r012_reconciliation` |

## Mutations (M001–M007)

| ID | Defect | Detected |
|---|---|---|
| M001 | Remove insufficient-stock protection | ✅ 3 divergent scenarios |
| M002 | Issue adds instead of subtracts | ✅ 5 divergent scenarios |
| M003 | Off-by-one decrement | ✅ 5 divergent scenarios |
| M004 | Location never updated on transfer | ✅ 1 divergent scenario |
| M005 | State change after rejection | ✅ 4 divergent scenarios |
| M006 | Duplicate transaction not recorded | ✅ 1 divergent scenario |
| M007 | Reconciliation omits a transaction | ✅ 1 divergent scenario |

**Detected: 7 of 7 by the 26-scenario differential suite.** Verified 2026-12-02 (111/111 tests passing).

---

## How Kiro Was Used

GhostTerminal was built entirely in Kiro:

- **7 spec groups** — requirements with WHEN/SHALL acceptance criteria, design docs, tracked tasks (`.kiro/specs/`)
- **5 steering files** — architecture, tech stack, verification philosophy, coding standards, product vision (`.kiro/steering/`)
- **4 agent hooks** — guard the frozen legacy baseline, run differential tests when the modern engine changes, run mutation tests when verification logic changes, collect failure evidence (`.kiro/hooks/`)
- **Autonomous implementation** — both engines, all 111 tests, the 7-screen frontend, and all documentation

Full audit trail: [docs/KIRO_USAGE.md](docs/KIRO_USAGE.md)

---

## What It Demonstrates

✅ Legacy terminal genuinely works (PHANTOM-9000 command set)
✅ Modern engine independently implements the same 12 rules
✅ 26/26 differential scenarios match without mutations
✅ Rules traceable: source → requirement → test → mutation
✅ Mutations change real execution; detection is observational, never metadata-based
✅ Counterexamples include reproduction steps and business impact
✅ Reports export as SHA-256-hashed JSON

## What It Does NOT Claim

- Matching fingerprints are **not** formal equivalence proofs — they prove matching serialized results for the executed suite only
- Property-based tests (100 examples per property) are **not** exhaustive verification
- No connection to real industrial equipment or customer data
- No regulatory, safety, or compliance certification

---

## Deployment

Configuration files are included for:
- **Railway** (backend): `backend/railway.json`, `backend/nixpacks.toml`, `backend/Procfile`
- **Render** (backend): root `render.yaml`
- **Vercel** (frontend): `frontend/vercel.json`

One-command deploy script: `./deploy.ps1` (requires `railway login` and `vercel login`)

Full guide: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

---

## Documentation

| Doc | Purpose |
|---|---|
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Components, pipeline, API reference |
| [BUSINESS_RULES](docs/BUSINESS_RULES.md) | The 12-rule catalogue |
| [VERIFICATION_CONTRACT](docs/VERIFICATION_CONTRACT.md) | What is compared vs. normalized |
| [MUTATION_LAB](docs/MUTATION_LAB.md) | Mutation specs and measured detection |
| [KIRO_USAGE](docs/KIRO_USAGE.md) | Genuine Kiro evidence |
| [SECURITY](docs/SECURITY.md) | Threat model and controls |
| [KNOWN_LIMITATIONS](docs/KNOWN_LIMITATIONS.md) | Honest gaps |
| [COMPETITION_COMPLIANCE](docs/COMPETITION_COMPLIANCE.md) | Kiroween 2026 requirements |
| [DEMO_SCRIPT](docs/DEMO_SCRIPT.md) | Video recording guide |
| [DEVPOST_SUBMISSION](docs/DEVPOST_SUBMISSION.md) | Submission draft |
| [BASELINE_AUDIT](docs/BASELINE_AUDIT.md) | Build audit |
| [DEPLOYMENT](docs/DEPLOYMENT.md) | Hosting guide |

---

## License

MIT — see [LICENSE](LICENSE)

Built with [Kiro](https://kiro.dev) for [Kiroween 2026](https://kiroween.devpost.com) — Resurrection category.
