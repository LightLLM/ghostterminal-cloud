# Devpost Submission Draft — GhostTerminal

## Project Title
GhostTerminal — Prove the Soul Survived

## Short Description (≤160 chars)
Resurrect legacy industrial software and verify that its critical business behaviour survives modernization. Built with Kiro.

## Category
Resurrection

## Inspiration

Every year, enterprise modernization projects lose critical business rules in translation. A warehouse management system gets rewritten, the new application looks correct in demo — and then production quietly starts accepting impossible inventory states. Stock goes negative. Reconciliation gaps appear. Nobody notices until a physical audit catches the discrepancy.

The problem isn't negligence. It's that legacy business rules are often embedded in code behaviours that were never formally documented. When you replace the code, you replace the rules you didn't know existed.

GhostTerminal is our attempt at a tool that makes this invisible loss visible — before deployment, not after.

## What It Does

GhostTerminal demonstrates a complete modernization verification workflow using a simulated 1988-era industrial inventory terminal (PHANTOM-9000, ACME Manufacturing):

1. **Legacy execution** — the PHANTOM-9000 terminal runs real commands with authentic green-screen output
2. **Soul Scanner** — Kiro extracts 12 business rules from the legacy source, each traceable to source function, requirement specification, and test
3. **Independent modern engine** — a fully independent Python/Pydantic implementation of the same business rules, without sharing legacy code
4. **Differential verification** — 25 curated scenarios execute on both engines with fresh independent state; outcomes, error categories, and quantities are compared
5. **Behavioural fingerprints** — SHA-256 hashes of canonical engine state provide a verifiable summary
6. **Ghost Hunter** — 7 controlled mutations inject real defects into the modern engine; verification detects the divergence through actual execution
7. **Evidence reports** — machine-readable JSON with SHA-256 integrity, downloadable from the browser

The demonstration is executable end-to-end: no scripted results, no fake verification animations.

## How We Built It

**Kiro was used throughout:**
- 7 spec groups (requirements → design → tasks) covering every functional area
- 5 steering files providing persistent project context (architecture, tech stack, verification philosophy, coding standards, product vision)
- 4 agent hooks automating quality gates (flag legacy baseline changes, run differential tests on modern engine changes, run mutation+property tests on verification logic changes, collect failure evidence on test file saves)
- Entire implementation built through Kiro's autonomous development session

**Technical stack:**
- Backend: Python 3.11, FastAPI 0.115, Pydantic v2, Hypothesis 6.x, Pytest 8.x
- Frontend: React 18, TypeScript strict mode, Vite 5, custom design system
- Verification: deterministic differential testing, property-based testing (Hypothesis), controlled mutation testing
- 63 tests all passing, TypeScript strict mode clean, production build successful

## Challenges

1. **Normalization without hiding divergences.** The engines produce structurally different outputs (legacy: formatted strings; modern: Pydantic models). The normalization layer had to be precise enough to compare semantics, loose enough to accept equivalent representations, and transparent (fully documented in VERIFICATION_CONTRACT.md).

2. **Genuine mutation detection.** Making M001–M007 affect real execution (not just metadata) while keeping the allowlist airtight. The verification engine must observe divergences through execution output, never by checking which mutation is active.

3. **Honest limitations.** M004 is partially undetectable in the single-location model; M006 is undetected by the scenario suite (only by unit tests). We document these gaps rather than inventing false detection metrics.

## Accomplishments

- 25 differential scenarios: 25/25 match without mutations; targeted mutations cause detected divergences
- 63 tests passing: 34 legacy engine, 7 differential, 13 mutation lab, 9 property-based
- 7 mutations with real execution effects; 5 detected by the differential suite
- Complete Kiro artifact set: 7 spec groups, 5 steering files, 4 hooks
- Full 7-screen React application built to production quality

## What We Learned

- Differential testing requires very precise normalization contracts — too loose and you miss real divergences, too strict and representation differences swamp semantic comparisons
- Property-based testing found boundary conditions we hadn't thought to include in curated scenarios
- Making mutation detection genuinely observational (not inspecting which mutation is active) is a more honest and more robust verification design
- Kiro's spec-driven workflow genuinely changed the development approach: writing acceptance criteria before code forced clarity about what "correct" means for each business rule

## What's Next

- **Real legacy adapters** — connect to actual mainframe emulators, flat-file readers, or database exports
- **Broader rule extraction** — use static analysis and LLM-assisted extraction on larger legacy codebases
- **Human-reviewed modernization** — workflow for engineers to review, approve, and annotate extracted rules
- **Enterprise verification workflow** — multi-dataset versioning, regression suite management, CI/CD integration
- **Multi-location inventory model** — make M004 fully detectable and demonstrate more complex conservation invariants

## Built With
Python, FastAPI, Pydantic, Hypothesis, Pytest, React, TypeScript, Vite, Kiro

## Links
- Repository: https://github.com/LightLLM/ghostterminal
- Demo: (URL pending deployment)
- Video: (URL pending recording)
