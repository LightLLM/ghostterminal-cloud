# GhostTerminal Project Status

**Last updated:** 2026-12-02
**Version:** 1.0.0
**Competition:** Kiroween 2026 — Resurrection category
**Deadline:** December 4, 2026, 2:00 PM PT

## Overall Status: DEPLOYED — awaiting demo video + Devpost submission

| | |
|---|---|
| Live app | https://ghostterminal-three.vercel.app |
| Live API | https://ghostterminal-api-production.up.railway.app ([/health](https://ghostterminal-api-production.up.railway.app/health), [/docs](https://ghostterminal-api-production.up.railway.app/docs)) |
| Repository | https://github.com/LightLLM/ghostterminal-cloud (public, MIT) |

---

## Component Status

| Component | Status | Notes |
|---|---|---|
| Legacy engine (PHANTOM-9000) | ✅ Complete | 12 rules, frozen baseline |
| Modern engine | ✅ Complete | Independent Pydantic implementation |
| Differential verification | ✅ Complete | 26 scenarios, 26/26 match clean |
| Mutation lab | ✅ Complete | **7/7 mutations detected** by suite |
| Property-based tests | ✅ Complete | Properties A/B/C/D/G |
| Counterexamples | ✅ Complete | Reproduction steps, business impact |
| Behavioural fingerprints | ✅ Complete | SHA-256 canonical state |
| Business rule catalogue | ✅ Complete | 12 rules, full traceability |
| FastAPI backend | ✅ Complete | Per-visitor session isolation (`X-Session-Id`) |
| React frontend | ✅ Complete | 7 screens, prod build passing |
| Kiro specs/steering/hooks | ✅ Complete | 7 / 5 / 4 — SPEC 03 at revision 2 |
| Documentation | ✅ Complete | 12 docs + screenshots |
| CI (GitHub Actions) | ✅ Complete | Full suite + build + verification gate on `master` |
| Git repository | ✅ Public | github.com/LightLLM/ghostterminal-cloud |
| Cloud deployment | ✅ Live | Railway (API) + Vercel (UI) |
| Demo video | ⏳ To do | Script ready (docs/DEMO_SCRIPT.md) |
| Devpost submission | ⏳ To do | Draft ready (docs/DEVPOST_SUBMISSION.md) |

## Test Summary (verified 2026-12-02)

- **114/114 backend tests passing** (42 API workflow, 36 legacy, 12 differential, 15 mutation, 9 property-based)
- TypeScript strict: 0 errors; Vite production build: success
- **Real-browser end-to-end against the live deployment** (Playwright/Chromium): every screen loads with zero console errors; the terminal rejects an over-issue (R001); Mirror World 26/26 with matching fingerprints; Ghost Hunter detects M001; Restore All; report generation. A second, independent visitor saw no mutations and no divergence while the first had M001 active.

## Release hardening (2026-12-02)

1. **Ghost Hunter stuck buttons** — the selected mutation was a stale copy, so after "Activate" the Verify button stayed disabled. Now derived from fresh server state.
2. **Shared public state** — any visitor's mutation affected everyone. Now per-tab sessions (ContextVar-scoped mutation set, LRU-bounded at 500).
3. **Terminal column overflow** — 10-character item IDs ran into the description in `INV LIST` / `TXN HIST`. Columns widened.
4. **CI never ran** — the workflow targeted `main`; the branch is `master`. Now runs the full suite.
5. M004's name now matches its behaviour; Mirror World copy reflects all compared fields.

## Remaining User Actions

1. Record demo video (≤3 min, public on YouTube) — docs/DEMO_SCRIPT.md
2. Devpost submission before Dec 4, 2:00 PM PT — docs/DEVPOST_SUBMISSION.md
3. Optional bonus prizes: #KiroweenHackathon26 social post; blog post

## Known Limitations

See docs/KNOWN_LIMITATIONS.md — in-memory sessions, fingerprint semantics, bounded property tests, single-location model.
