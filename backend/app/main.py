"""GhostTerminal FastAPI Application.

Endpoints:
  /health                    — Health check
  /api/legacy/command        — Execute legacy terminal command
  /api/modern/receive        — Receive stock (modern)
  /api/modern/issue          — Issue stock (modern)
  /api/modern/transfer       — Transfer stock (modern)
  /api/modern/adjust         — Adjust stock (modern)
  /api/modern/items          — List items (modern)
  /api/modern/transactions   — Transaction history (modern)
  /api/verify/run            — Run differential verification
  /api/verify/scenarios      — List scenarios
  /api/mutations/list        — List all mutations
  /api/mutations/activate    — Activate a mutation
  /api/mutations/deactivate  — Deactivate a mutation
  /api/mutations/clear       — Clear all mutations
  /api/rules                 — List business rules
  /api/report/generate       — Generate verification evidence report
"""
import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import settings
from .legacy.engine import LegacyEngine, BANNER
from .modern.engine import ModernEngine, get_active_mutations
from .modern.models import (
    AdjustRequest,
    IssueRequest,
    OperationResult,
    ReceiveRequest,
    TransferRequest,
)
from .verification.business_rules import get_all_rules, get_rule_dict, RULES
from .verification.differential import DifferentialEngine
from .verification.mutation_lab import MutationLab, MUTATIONS
from .verification.counterexample import explain_divergence


@asynccontextmanager
async def _lifespan(_: FastAPI):
    _load_fixtures()
    _reset_engines()
    yield


app = FastAPI(
    title="GhostTerminal API",
    description="Bring dead software back to life. Prove its soul survived.",
    version=settings.app_version,
    lifespan=_lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # permissive for demo; set CORS_ORIGINS env var to tighten
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ------------------------------------------------------------------ #
#  State                                                              #
# ------------------------------------------------------------------ #

# Single-session legacy engine (demo mode)
_legacy_engine = LegacyEngine()
_modern_engine = ModernEngine()
_mutation_lab = MutationLab()
_fixture_data: list[dict] = []
_fixture_version: str = "1.0.0"


def _load_fixtures():
    global _fixture_data, _fixture_version
    fixture_path = Path(settings.fixtures_path) / "inventory_baseline.json"
    if fixture_path.exists():
        with open(fixture_path) as f:
            data = json.load(f)
        _fixture_data = data.get("items", [])
        _fixture_version = data.get("version", "1.0.0")
    else:
        _fixture_data = []


def _reset_engines():
    global _legacy_engine, _modern_engine
    _legacy_engine = LegacyEngine()
    _legacy_engine.load_fixture(_fixture_data)
    _modern_engine = ModernEngine()
    _modern_engine.load_fixture(_fixture_data)


# ------------------------------------------------------------------ #
#  Health                                                             #
# ------------------------------------------------------------------ #

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": settings.app_version,
        "fixture_version": _fixture_version,
        "active_mutations": list(get_active_mutations()),
    }


# ------------------------------------------------------------------ #
#  Legacy terminal                                                    #
# ------------------------------------------------------------------ #

class CommandRequest(BaseModel):
    command: str
    reset: bool = False


@app.post("/api/legacy/command")
async def legacy_command(req: CommandRequest):
    if req.reset:
        _reset_engines()
    output = _legacy_engine.execute(req.command)
    return {
        "command": req.command,
        "output": output,
        "tx_count": len(_legacy_engine.state.transactions),
    }


@app.post("/api/legacy/reset")
async def legacy_reset():
    _reset_engines()
    return {"status": "reset", "output": BANNER}


@app.get("/api/legacy/items")
async def legacy_items(location: Optional[str] = Query(None)):
    items = []
    for item in sorted(_legacy_engine.state.items.values(), key=lambda x: x.item_id):
        if location and item.location != location.upper():
            continue
        items.append({
            "item_id": item.item_id,
            "description": item.description,
            "unit": item.unit,
            "location": item.location,
            "quantity": item.quantity,
            "reorder_point": item.reorder_point,
            "max_quantity": item.max_quantity,
        })
    return {"items": items}


# ------------------------------------------------------------------ #
#  Modern engine                                                      #
# ------------------------------------------------------------------ #

@app.post("/api/modern/receive")
async def modern_receive(req: ReceiveRequest):
    return _modern_engine.receive(req).model_dump()


@app.post("/api/modern/issue")
async def modern_issue(req: IssueRequest):
    return _modern_engine.issue(req).model_dump()


@app.post("/api/modern/transfer")
async def modern_transfer(req: TransferRequest):
    return _modern_engine.transfer(req).model_dump()


@app.post("/api/modern/adjust")
async def modern_adjust(req: AdjustRequest):
    return _modern_engine.adjust(req).model_dump()


@app.get("/api/modern/items")
async def modern_items(location: Optional[str] = Query(None)):
    items = _modern_engine.list_items(location)
    return {"items": [i.model_dump() for i in items]}


@app.get("/api/modern/transactions")
async def modern_transactions(limit: int = Query(20, ge=1, le=1000)):
    txns = _modern_engine.get_transactions(limit)
    return {
        "transactions": [
            {
                **t.model_dump(),
                "timestamp": t.timestamp.isoformat(),
            }
            for t in txns
        ]
    }


@app.get("/api/modern/reconcile")
async def modern_reconcile():
    return _modern_engine.reconcile().model_dump()


@app.post("/api/modern/reset")
async def modern_reset():
    global _modern_engine
    _modern_engine = ModernEngine()
    _modern_engine.load_fixture(_fixture_data)
    return {"status": "reset"}


# ------------------------------------------------------------------ #
#  Verification                                                       #
# ------------------------------------------------------------------ #

class VerifyRequest(BaseModel):
    scenario_ids: Optional[list[str]] = None  # None = all
    fresh_engines: bool = True


@app.post("/api/verify/run")
async def verify_run(req: VerifyRequest):
    scenarios_path = Path(settings.fixtures_path) / "scenarios.json"
    with open(scenarios_path) as f:
        suite = json.load(f)
    all_scenarios = suite.get("scenarios", [])

    if req.scenario_ids:
        scenarios = [s for s in all_scenarios if s["id"] in req.scenario_ids]
    else:
        scenarios = all_scenarios

    engine = DifferentialEngine(_fixture_data, _fixture_version)
    report = engine.run_scenarios(scenarios)

    # Build counterexamples
    counterexamples = []
    for sr in report.scenarios:
        if sr.diverged:
            cx = explain_divergence(sr)
            if cx:
                counterexamples.append({
                    "scenario_id": cx.scenario_id,
                    "first_divergent_op": cx.first_divergent_op,
                    "legacy_result": cx.legacy_result,
                    "modern_result": cx.modern_result,
                    "field_differences": cx.field_differences,
                    "violated_rule": cx.violated_rule,
                    "reproduction": cx.reproduction,
                    "business_impact": cx.business_impact,
                    "explanation": cx.explanation,
                })

    return {
        "report_id": report.report_id,
        "timestamp": report.timestamp,
        "total_scenarios": report.total_scenarios,
        "matched_scenarios": report.matched_scenarios,
        "diverged_scenarios": report.diverged_scenarios,
        "active_mutations": report.active_mutations,
        "legacy_fingerprint": report.legacy_fingerprint,
        "modern_fingerprint": report.modern_fingerprint,
        "fingerprints_match": report.fingerprints_match,
        "sha256": report.sha256,
        "scenarios": [
            {
                "id": sr.scenario_id,
                "description": sr.description,
                "diverged": sr.diverged,
                "first_divergence_idx": sr.first_divergence_idx,
                "fingerprints_match": sr.fingerprints_match,
                "invariant_violations": sr.invariant_violations,
                "operations": [
                    {
                        "command": op.command,
                        "outcome_match": op.outcome_match,
                        "legacy_accepted": op.legacy_normalized.get("accepted"),
                        "modern_accepted": op.modern_normalized.get("accepted"),
                        "legacy_qty": op.legacy_qty_after,
                        "modern_qty": op.modern_qty_after,
                        "diverged": op.diverged,
                        "divergence_reason": op.divergence_reason,
                    }
                    for op in sr.operations
                ],
            }
            for sr in report.scenarios
        ],
        "counterexamples": counterexamples,
    }


@app.get("/api/verify/scenarios")
async def list_scenarios():
    scenarios_path = Path(settings.fixtures_path) / "scenarios.json"
    with open(scenarios_path) as f:
        suite = json.load(f)
    return suite


# ------------------------------------------------------------------ #
#  Mutations                                                          #
# ------------------------------------------------------------------ #

class MutationAction(BaseModel):
    mutation_id: str


@app.get("/api/mutations/list")
async def list_mutations():
    specs = _mutation_lab.list_all()
    active = set(get_active_mutations())
    return {
        "mutations": [
            {
                "id": m.id,
                "name": m.name,
                "description": m.description,
                "affected_rule": m.affected_rule,
                "affected_method": m.affected_method,
                "expected_behaviour": m.expected_behaviour,
                "mutated_behaviour": m.mutated_behaviour,
                "business_consequence": m.business_consequence,
                "detected_by_scenarios": m.detected_by_scenarios,
                "active": m.id in active,
            }
            for m in specs
        ],
        "active": list(active),
    }


@app.post("/api/mutations/activate")
async def activate_mutation(req: MutationAction):
    if req.mutation_id not in settings.allowed_mutation_ids:
        raise HTTPException(status_code=400, detail="Mutation ID not in allowlist")
    success = _mutation_lab.activate(req.mutation_id)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid mutation ID")
    return {"activated": req.mutation_id, "active": _mutation_lab.get_active()}


@app.post("/api/mutations/deactivate")
async def deactivate_mutation(req: MutationAction):
    if req.mutation_id not in settings.allowed_mutation_ids:
        raise HTTPException(status_code=400, detail="Mutation ID not in allowlist")
    _mutation_lab.deactivate(req.mutation_id)
    return {"deactivated": req.mutation_id, "active": _mutation_lab.get_active()}


@app.post("/api/mutations/clear")
async def clear_mutations():
    _mutation_lab.clear_all()
    return {"status": "cleared", "active": []}


# ------------------------------------------------------------------ #
#  Business rules                                                     #
# ------------------------------------------------------------------ #

@app.get("/api/rules")
async def list_rules():
    return {"rules": [get_rule_dict(r) for r in RULES]}


@app.get("/api/rules/{rule_id}")
async def get_rule(rule_id: str):
    d = get_rule_dict(rule_id.upper())
    if not d:
        raise HTTPException(status_code=404, detail="Rule not found")
    return d


# ------------------------------------------------------------------ #
#  Report generation                                                  #
# ------------------------------------------------------------------ #

@app.post("/api/report/generate")
async def generate_report():
    scenarios_path = Path(settings.fixtures_path) / "scenarios.json"
    with open(scenarios_path) as f:
        suite = json.load(f)
    all_scenarios = suite.get("scenarios", [])

    engine = DifferentialEngine(_fixture_data, _fixture_version)
    report = engine.run_scenarios(all_scenarios)

    return {
        "report_id": report.report_id,
        "timestamp": report.timestamp,
        "app_version": settings.app_version,
        "dataset_version": report.dataset_version,
        "scenario_suite_version": report.scenario_suite_version,
        "active_mutations": report.active_mutations,
        "total_scenarios": report.total_scenarios,
        "matched_scenarios": report.matched_scenarios,
        "diverged_scenarios": report.diverged_scenarios,
        "legacy_fingerprint": report.legacy_fingerprint,
        "modern_fingerprint": report.modern_fingerprint,
        "fingerprints_match": report.fingerprints_match,
        "sha256": report.sha256,
        "rules_count": len(RULES),
        "known_limitations": [
            "Fingerprint equality proves matching serialized results for this scenario suite only.",
            "It does not constitute formal equivalence proof.",
            "Property-based tests are bounded (max 100 examples by default).",
            "Mutation M004 has limited detectability in the single-location inventory model.",
        ],
    }
