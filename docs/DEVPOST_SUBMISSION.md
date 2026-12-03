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
4. **Differential verification** — 26 curated scenarios execute on both engines with fresh independent state; outcomes, error categories, quantities, locations, transaction counts and reconciliation totals are compared
5. **Behavioural fingerprints** — SHA-256 hashes of canonical engine state provide a verifiable summary
6. **Ghost Hunter** — 7 controlled mutations inject real defects into the modern engine; verification detects the divergence through actual execution
7. **Evidence reports** — machine-readable JSON with SHA-256 integrity, downloadable from the browser

The demonstration is executable end-to-end: no scripted results, no fake verification animations.

## How We Built It

**Spec-driven with Kiro.** GhostTerminal's claim, "the business rules survived", is only credible if the rules are written down independently of both implementations. So we wrote them first:

- **7 specs** (requirements with `WHEN … THE SYSTEM SHALL …` acceptance criteria → design → task checklists). The 12 business rules are defined once in SPEC 01, implemented twice (legacy oracle + independent modern engine), checked by Hypothesis properties (SPEC 04), and attacked by 7 mutations (SPEC 05). When an audit found 3 mutations slipping past the verifier, we strengthened the comparison and published **SPEC 03 revision 2**. The tests were never weakened. Detection went from 5/7 to 7/7.
- **5 steering files.** The most important is `verification-philosophy.md` (always included): never fabricate results, never weaken a test, never modify the oracle to hide a defect, always report the denominator. `coding-standards.md` uses `fileMatch` so it only loads when editing code.
- **4 agent hooks on file save:**
  - modern engine → run the differential suite;
  - verifier → run mutation + property tests;
  - legacy oracle → agent review guard (bug fix vs. forbidden concealment);
  - tests → failure-evidence collector with exact repro commands.
- **Property-based testing:** five Hypothesis properties (no negative stock, transfer conservation, rejection preserves state, deterministic replay, engines agree) run against both engines.
- **Handoff:** when Kiro credits ran low, final release hardening (per-visitor sessions, a UI state bug, deployment) was finished with Claude Code against the same `.kiro` specs and steering. The written specs and philosophy made that handoff seamless. Full write-up: docs/KIRO_USAGE.md in the repo.

**Technical stack:**
- Backend: Python 3.11, FastAPI 0.115, Pydantic v2, Hypothesis 6.x, Pytest 8.x
- Frontend: React 18, TypeScript strict mode, Vite 5, custom design system
- Verification: deterministic differential testing, property-based testing (Hypothesis), controlled mutation testing
- 114 tests all passing, TypeScript strict mode clean, production build successful; CI on every push

## Challenges

1. **Normalization without hiding divergences.** The engines produce structurally different outputs (legacy: formatted strings; modern: Pydantic models). The normalization layer had to be precise enough to compare semantics, loose enough to accept equivalent representations, and transparent (fully documented in VERIFICATION_CONTRACT.md).

2. **Genuine mutation detection.** Making M001–M007 affect real execution (not just metadata) while keeping the allowlist airtight. The verification engine must observe divergences through execution output, never by checking which mutation is active.

3. **Closing detection gaps honestly.** Our first audit found that M004, M006 and M007 slipped past the scenario suite. Instead of weakening mutations or faking metrics, we strengthened the differential engine to compare item locations, transaction-record counts and reconciliation totals, and added scenario S026. The result: 7 of 7 mutations are detected through real execution.

## Accomplishments

- 26 differential scenarios: 26/26 match without mutations; targeted mutations cause detected divergences
- 114 tests passing: 42 API workflow, 36 legacy engine, 12 differential, 15 mutation lab, 9 property-based
- 7 mutations with real execution effects; all 7 detected by the differential suite
- Complete Kiro artifact set: 7 spec groups, 5 steering files, 4 hooks
- Full 7-screen React application, deployed publicly with per-visitor session isolation, so many judges can inject mutations at once without seeing each other's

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
- **Multi-location inventory model** — demonstrate richer conservation invariants (stock split across bays)

## Built With
Python, FastAPI, Pydantic, Hypothesis, Pytest, React, TypeScript, Vite, Kiro

## Links
- Repository: https://github.com/LightLLM/ghostterminal-cloud
- Live app: https://ghostterminal-three.vercel.app (no login required)
- API: https://ghostterminal-api-production.up.railway.app/docs
- Video: (add YouTube URL after recording)
