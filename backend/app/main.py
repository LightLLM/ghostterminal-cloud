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
import re
from collections import OrderedDict
from dataclasses import dataclass, field
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import settings
from .legacy.engine import LegacyEngine, BANNER
from .modern.engine import (
    ModernEngine,
    default_mutation_scope,
    get_active_mutations,
    use_mutation_scope,
)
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

_mutation_lab = MutationLab()
_fixture_data: list[dict] = []
_fixture_version: str = "1.0.0"


@dataclass
class Session:
    """One visitor's interactive state: both engines plus their mutation set.

    The public demo is used by many people at once (e.g. hackathon judges).
    Each browser tab sends its own X-Session-Id, so activating M001 in one
    tab never makes another visitor's verification diverge. Requests without
    a session id share the "default" session, which preserves the original
    single-session behaviour for curl, scripts and the test suite.
    """
    legacy: LegacyEngine
    modern: ModernEngine
    mutations: set[str] = field(default_factory=set)


_MAX_SESSIONS = 500
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
_sessions: "OrderedDict[str, Session]" = OrderedDict()


def _fresh_engines() -> tuple[LegacyEngine, ModernEngine]:
    legacy = LegacyEngine()
    legacy.load_fixture(_fixture_data)
    modern = ModernEngine()
    modern.load_fixture(_fixture_data)
    return legacy, modern


def _new_session(sid: str) -> Session:
    legacy, modern = _fresh_engines()
    # The default session shares the process-wide mutation set used when no
    # scope is bound, so module-level helpers and the API stay consistent.
    mutations = default_mutation_scope() if sid == "default" else set()
    return Session(legacy=legacy, modern=modern, mutations=mutations)


async def _session(x_session_id: Optional[str] = Header(None)) -> Session:
    """Resolve (or create) the caller's session and bind its mutation scope.

    Async on purpose: FastAPI runs async dependencies in the endpoint's own
    task, so the ContextVar bound here is visible to the endpoint body.
    """
    sid = x_session_id if x_session_id and _SESSION_ID_RE.match(x_session_id) else "default"
    sess = _sessions.get(sid)
    if sess is None:
        sess = _new_session(sid)
        _sessions[sid] = sess
        while len(_sessions) > _MAX_SESSIONS:
            oldest = next(iter(_sessions))
            if oldest == "default":
                _sessions.move_to_end("default")
                continue
            _sessions.pop(oldest)
    else:
        _sessions.move_to_end(sid)
    use_mutation_scope(sess.mutations)
    return sess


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


def _reset_engines(sess: Optional[Session] = None):
    """Reset one session's engines, or (at startup) drop all sessions."""
    if sess is None:
        _sessions.clear()
        _sessions["default"] = _new_session("default")
        return
    sess.legacy, sess.modern = _fresh_engines()


# ------------------------------------------------------------------ #
#  Health                                                             #
# ------------------------------------------------------------------ #

@app.get("/health")
async def health(s: Session = Depends(_session)):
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
async def legacy_command(req: CommandRequest, s: Session = Depends(_session)):
    if req.reset:
        _reset_engines(s)
    output = s.legacy.execute(req.command)
    return {
        "command": req.command,
        "output": output,
        "tx_count": len(s.legacy.state.transactions),
    }


@app.post("/api/legacy/reset")
async def legacy_reset(s: Session = Depends(_session)):
    _reset_engines(s)
    return {"status": "reset", "output": BANNER}


@app.get("/api/legacy/items")
async def legacy_items(location: Optional[str] = Query(None), s: Session = Depends(_session)):
    items = []
    for item in sorted(s.legacy.state.items.values(), key=lambda x: x.item_id):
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
async def modern_receive(req: ReceiveRequest, s: Session = Depends(_session)):
    return s.modern.receive(req).model_dump()


@app.post("/api/modern/issue")
async def modern_issue(req: IssueRequest, s: Session = Depends(_session)):
    return s.modern.issue(req).model_dump()


@app.post("/api/modern/transfer")
async def modern_transfer(req: TransferRequest, s: Session = Depends(_session)):
    return s.modern.transfer(req).model_dump()


@app.post("/api/modern/adjust")
async def modern_adjust(req: AdjustRequest, s: Session = Depends(_session)):
    return s.modern.adjust(req).model_dump()


@app.get("/api/modern/items")
async def modern_items(location: Optional[str] = Query(None), s: Session = Depends(_session)):
    items = s.modern.list_items(location)
    return {"items": [i.model_dump() for i in items]}


@app.get("/api/modern/transactions")
async def modern_transactions(limit: int = Query(20, ge=1, le=1000), s: Session = Depends(_session)):
    txns = s.modern.get_transactions(limit)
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
async def modern_reconcile(s: Session = Depends(_session)):
    return s.modern.reconcile().model_dump()


@app.post("/api/modern/reset")
async def modern_reset(s: Session = Depends(_session)):
    s.modern = ModernEngine()
    s.modern.load_fixture(_fixture_data)
    return {"status": "reset"}


# ------------------------------------------------------------------ #
#  Verification                                                       #
# ------------------------------------------------------------------ #

class VerifyRequest(BaseModel):
    scenario_ids: Optional[list[str]] = None  # None = all
    fresh_engines: bool = True


@app.post("/api/verify/run")
async def verify_run(req: VerifyRequest, s: Session = Depends(_session)):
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
async def list_mutations(s: Session = Depends(_session)):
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
async def activate_mutation(req: MutationAction, s: Session = Depends(_session)):
    if req.mutation_id not in settings.allowed_mutation_ids:
        raise HTTPException(status_code=400, detail="Mutation ID not in allowlist")
    success = _mutation_lab.activate(req.mutation_id)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid mutation ID")
    return {"activated": req.mutation_id, "active": _mutation_lab.get_active()}


@app.post("/api/mutations/deactivate")
async def deactivate_mutation(req: MutationAction, s: Session = Depends(_session)):
    if req.mutation_id not in settings.allowed_mutation_ids:
        raise HTTPException(status_code=400, detail="Mutation ID not in allowlist")
    _mutation_lab.deactivate(req.mutation_id)
    return {"deactivated": req.mutation_id, "active": _mutation_lab.get_active()}


@app.post("/api/mutations/clear")
async def clear_mutations(s: Session = Depends(_session)):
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
async def generate_report(s: Session = Depends(_session)):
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
            "Each item occupies a single location; multi-bay conservation is not modelled.",
        ],
    }
