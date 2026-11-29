# GhostTerminal Demo Script

**Target duration:** 2 minutes 50 seconds
**Audience:** Kiroween 2026 judges

## Setup Checklist
- [ ] Backend running: `cd backend && .venv/Scripts/uvicorn app.main:app --reload`
- [ ] Frontend running: `cd frontend && npm run dev`
- [ ] Browser open to http://localhost:5173
- [ ] No mutations active (check /health or Ghost Hunter screen)
- [ ] Screen recording started

---

## 0:00–0:15 — The Problem

**Show:** Resurrection Chamber screen
**Say:** "Every year, organizations replace legacy software and lose critical business rules in the process. The modern rewrite looks correct — until a production incident reveals inventory has been going negative for months. GhostTerminal solves this."

---

## 0:15–0:35 — The Legacy Terminal

**Navigate to:** The Ghost
**Action:** Click "INV LIST" in quick commands
**Say:** "This is the PHANTOM-9000 — a 1988-era industrial inventory terminal. It's genuinely running original business rules."

**Action:** Click "INV ISSU BOLT-M12 9999 A1"
**Say:** "Watch: I try to issue 9999 units from 500 in stock. The system rejects it. That's business rule R001 — inventory cannot go negative."

---

## 0:35–0:55 — Soul Scanner

**Navigate to:** Soul Scanner
**Action:** Click on "R001"
**Say:** "Kiro extracted 12 business rules from the legacy source code, each traceable to the exact function, test, and requirement. R001 maps to this Kiro spec requirement..."

**Show:** The requirement text, source file, associated tests

---

## 0:55–1:20 — Modern Engine

**Navigate to:** Resurrection Lab
**Action:** Try to issue BOLT-M12 qty 9999 from location A1
**Say:** "The modern engine — independently rewritten, no shared business logic — correctly rejects the same operation."

**Navigate to:** Mirror World
**Action:** Click "RUN VERIFICATION"
**Say:** "Differential verification runs both engines on 25 identical scenarios. All 25 match. The fingerprints match. The soul survived."

---

## 1:20–1:55 — Inject a Mutation

**Navigate to:** Ghost Hunter
**Action:** Select M001 — "Remove Insufficient-Stock Protection"
**Say:** "Now I inject a real defect. This mutation disables the R001 check in the modern engine."
**Action:** Click "ACTIVATE MUTATION"
**Action:** Click "VERIFY"
**Say:** "Watch verification detect the divergence..."

**Show:** The divergence result — modern engine accepted the over-issue; legacy rejected it.

---

## 1:55–2:20 — The Counterexample

**Navigate to:** Mirror World → S003
**Say:** "Here's the counterexample. Initial stock: 500 BOLT-M12. Issue 9999 units. Legacy: rejected, stock unchanged at 500. Modern (mutated): accepted, stock is now minus 9499. Violated rule: R001."

**Show:** Business impact text: "The modern application could record inventory that does not physically exist."

---

## 2:20–2:40 — Restore and Kiro Evidence

**Navigate to:** Ghost Hunter
**Action:** Click "Restore All" to clear mutations
**Navigate to:** Mirror World
**Action:** Click "RUN VERIFICATION" again
**Show:** 25/25 matched

**Navigate to:** Verification Report
**Action:** Click "GENERATE REPORT" then "DOWNLOAD JSON"
**Say:** "Every run generates a machine-readable evidence report with SHA-256 integrity hash. Fully reproducible."

---

## 2:40–2:50 — Close

**Show:** Resurrection Chamber
**Say:** "GhostTerminal: bring dead software back to life. Prove its soul survived. Built with Kiro at Kiroween 2026."

---

## Post-Recording Checklist
- [ ] Video under 3 minutes
- [ ] All verification steps show real results (not animations)
- [ ] Counterexample clearly visible
- [ ] Kiro usage visible (specs/steering on screen or mentioned)
- [ ] No mutations accidentally left active
