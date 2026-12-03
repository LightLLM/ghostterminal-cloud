# How Kiro Built GhostTerminal

GhostTerminal is a **spec-driven** project. Every feature exists because a Kiro spec required it, every rule is traceable to a requirement, and agent hooks turned the verification philosophy into automatic quality gates. Everything below is checked into [`.kiro/`](../.kiro) so judges can inspect the real artifacts.

```
.kiro/
├── steering/   5 files  — persistent project memory (always / fileMatch inclusion)
├── specs/      7 specs  — requirements (WHEN/SHALL) → design → tracked tasks
└── hooks/      4 hooks  — PostFileSave quality gates (2 command hooks, 2 agent hooks)
```

---

## 1. Spec-driven development

The product was decomposed into seven specs *before* any code was written. Each spec has requirements written as EARS-style `WHEN … THE SYSTEM SHALL …` acceptance criteria, and a `tasks.md` checklist that Kiro executed task-by-task.

| Spec | Folder | What it pinned down |
|---|---|---|
| 01 Legacy extraction | [`legacy-extraction/`](../.kiro/specs/legacy-extraction) | The 12 PHANTOM-9000 business rules (R001–R012), with design doc |
| 02 Modern implementation | [`modern-implementation/`](../.kiro/specs/modern-implementation) | Independent Pydantic engine — *must not import legacy code* |
| 03 Differential verification | [`differential-verification/`](../.kiro/specs/differential-verification) | What is compared, what is normalized, the scenario suite, fingerprints, counterexamples |
| 04 Property-based testing | [`property-testing/`](../.kiro/specs/property-testing) | Properties A–G as executable invariants |
| 05 Mutation lab | [`mutation-lab/`](../.kiro/specs/mutation-lab) | 7 allowlisted mutations with real execution effects |
| 06 Verification evidence | [`verification-evidence/`](../.kiro/specs/verification-evidence) | SHA-256 reports, reproducibility |
| 07 UX & release | [`ux-release/`](../.kiro/specs/ux-release) | 7 screens, design system, release readiness |

### Why specs beat vibe coding here

GhostTerminal's whole claim is *"we can prove the business rules survived"*. That claim is only credible if "the business rules" are written down independently of either implementation. Specs gave us exactly that:

- **The spec is the oracle's contract.** R001 ("inventory cannot become negative") is defined once in SPEC 01, implemented twice (legacy + modern), tested by property A, and attacked by mutation M001. The Soul Scanner screen shows that chain for every rule.
- **Acceptance criteria became tests almost verbatim.** `WHEN M001 is active, scenario S003 SHALL diverge` is literally an assertion in `test_mutation_lab.py`.
- **Specs evolved instead of rotting.** A full-suite audit showed M004/M006/M007 slipping past the differential engine. The fix strengthened the comparison, and was then written back into the spec as **SPEC 03 revision 2** (requirement 6 *Complete Mutation Coverage*, requirement 7 *Shared-Deployment Isolation*, tasks T13–T20). Detection went from 5/7 to **7/7**, and the spec still describes the system exactly.

With vibe coding, the "rules" would have lived in whichever implementation was written first. The differential test would then have been comparing the code against itself.

---

## 2. Steering — persistent project memory

| File | Inclusion | Why it mattered |
|---|---|---|
| [`product.md`](../.kiro/steering/product.md) | always | Mission, audience, the "prove the soul survived" framing |
| [`architecture.md`](../.kiro/steering/architecture.md) | always | Pipeline and the hard boundary: *modern never imports legacy* |
| [`tech.md`](../.kiro/steering/tech.md) | always | Stack, design tokens, conventions |
| [`verification-philosophy.md`](../.kiro/steering/verification-philosophy.md) | always | Honesty / independence / reproducibility / precision rules |
| [`coding-standards.md`](../.kiro/steering/coding-standards.md) | `fileMatch` `**/*.py`, `**/*.ts`, `**/*.tsx` | Loaded only when editing code, keeping context lean |

**The strategy that made the biggest difference:** `verification-philosophy.md`. It's a short list of non-negotiables:

- never fabricate results;
- never weaken a test to make it pass;
- never modify the legacy oracle to hide a modern defect;
- always report the denominator.

Because it was `inclusion: always`, every Kiro session started with these rules. When mutations went undetected, the gap was documented as a known limitation ("5 of 7") rather than hidden. Later it was closed by strengthening the comparison instead of weakening the mutations. That honesty is why the final 7/7 can be trusted.

---

## 3. Agent hooks — the verification loop, automated

| Hook | Trigger (PostFileSave) | Type | What it does |
|---|---|---|---|
| [`differential-on-modern-change`](../.kiro/hooks/differential-on-modern-change.json) | `backend/app/modern/**/*.py` | command | Runs the differential suite. Any behaviour drift in the rewrite is caught on save |
| [`mutation-tests-on-verification-change`](../.kiro/hooks/mutation-tests-on-verification-change.json) | `backend/app/verification/**/*.py` | command | Runs mutation + property tests. Proves the *verifier* still catches defects after it's edited |
| [`guard-legacy-baseline`](../.kiro/hooks/guard-legacy-baseline.json) | `backend/app/legacy/**/*.py` | agent | Asks the agent to justify any change to the frozen oracle: bug fix, concealment (forbidden), or contract change |
| [`collect-failure-evidence`](../.kiro/hooks/collect-failure-evidence.json) | `backend/tests/**/*.py` | agent | Runs the suite and produces failure evidence + exact `pytest` reproduction. Instructed never to weaken tests |

Together they form a closed loop:

```mermaid
flowchart LR
  S[Spec: WHEN/SHALL] --> C[Code change]
  C -- save modern/* --> H1[Hook: differential suite]
  C -- save verification/* --> H2[Hook: mutation + property tests]
  C -- save legacy/* --> H3[Hook: oracle guard review]
  H1 & H2 & H3 --> E[Evidence / failure report]
  E --> S
```

The guard hook's questions also shaped work done outside Kiro. Widening the `INV LIST` columns for 10-character item IDs touched `backend/app/legacy/`. That change got the same review the hook demands: presentation-only, the record layout used by no business rule, and all tests unchanged.

---

## 4. Property-based testing

SPEC 04 turned the business rules into universal properties, run with Hypothesis (100 examples each) against **both** engines:

| Property | Statement |
|---|---|
| A | Accepted operations never produce negative inventory |
| B | Internal transfers conserve total inventory |
| C | Rejected operations preserve business state |
| D | Deterministic replay produces identical observable results |
| G | Legacy and modern agree on accept/reject for equivalent inputs |

PBT complements the 26 hand-picked scenarios. Curated scenarios encode the cases we thought of. Hypothesis searches item × quantity × location space for the ones we didn't. Property G is the generative version of the differential test: it checks that the two independent engines agree on arbitrary inputs, not just the curated ones. All properties hold on the unmutated engines.

---

## 5. Development timeline

| When | Tool | What happened |
|---|---|---|
| Nov 29 | Kiro | Specs, steering and hooks authored; v1.0 built task-by-task (`dabd6bc`): both engines, differential/mutation/property suites, 7-screen UI, docs |
| Nov 29 – Dec 2 | Kiro | Requirements fix, deployment configs, README (`29c9e9b` → `2e18aac`). Full workflow audit and the mutation-coverage work: location / transaction-count / reconciliation comparison, scenario S026, 39-test API workflow suite, FastAPI lifespan and Pydantic settings migrations (`d799cba`) |
| Dec 2 – 3 | Claude Code (after Kiro credits ran low) | Re-verified that work (`c2ac977`), then recorded it in the specs as SPEC 03 revision 2. Release hardening against the same `.kiro` specs and steering: per-visitor session isolation, Ghost Hunter state bug, terminal column alignment, CI fix, public deployment and real-browser end-to-end verification (`820e1c6` onward). These commits carry a `Co-Authored-By: Claude` trailer. Kiro hooks fire inside Kiro, so for this phase the same gates were run by hand (full suite on every change) |

The `.kiro` artifacts were the handoff contract. Because requirements, philosophy and quality gates were all written down, a different agent could continue the project without drifting from its rules. New work was added as spec tasks (SPEC 03 T13–T20, SPEC 07 T11–T15) instead of being bolted on.

---

## 6. Verified results

| Suite | Tests |
|---|---|
| API workflows (end-to-end, incl. session isolation) | 42 |
| Legacy engine (R001–R012) | 36 |
| Differential (26 scenarios + mutations) | 12 |
| Mutation lab | 15 |
| Property-based (A/B/C/D/G) | 9 |
| **Total** | **114 passing** |

- Clean differential run: **26/26 scenarios match**, legacy and modern fingerprints identical
- Mutation detection: **7/7** (M001–M007), each through observed execution only
- CI (GitHub Actions) runs the full suite, the frontend type-check/build, and a clean differential verification on every push

---

## Human review decisions

- Allowlisted mutations (named code-path flags), never arbitrary code execution
- Deterministic counterexample templates, so no external AI API is needed at runtime
- Close detection gaps by strengthening the comparison, never by weakening mutations or tests
- Single-location inventory model kept, because it matches the PHANTOM-9000 contract
- Per-visitor sessions on the public deployment, so judges never see each other's mutations
