"""Differential Verification Engine.

For each scenario:
1. Load identical versioned initial state into both engines.
2. Execute the same operation on each engine independently.
3. Normalize genuinely equivalent representations.
4. Compare observable outputs and business-significant state.
5. Evaluate independent business invariants.
6. Record all divergences and produce reproducible reports.

What IS compared:
  - Accepted vs rejected operation outcome
  - Error category (insufficient_stock, invalid_item, invalid_location,
    invalid_quantity, unknown)
  - Item quantity after operation
  - Total inventory across all items (transfer conservation)
  - Transaction count

What is NOT compared (documented normalization):
  - Exact transaction IDs (sequential counters differ)
  - Timestamps (wall-clock differs)
  - Exact error message wording (style differs)
  - Whitespace and padding in legacy terminal output
"""
import copy
import json
import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from ..legacy.engine import LegacyEngine
from ..legacy.models import LegacyState
from ..modern.engine import ModernEngine
from ..modern.models import (
    AdjustRequest,
    IssueRequest,
    OperationResult,
    OperationType,
    ReceiveRequest,
    TransferRequest,
)
from pydantic import ValidationError


# ------------------------------------------------------------------ #
#  Result normalisation                                               #
# ------------------------------------------------------------------ #

def normalize_outcome(text_or_result: Any) -> dict:
    """Normalize a legacy string output or modern OperationResult.

    Returns:
      {
        "accepted": bool,
        "error_category": str | None,  # one of: insufficient_stock, invalid_item,
                                        #         invalid_location, invalid_quantity, unknown
      }
    """
    if isinstance(text_or_result, str):
        return _normalize_legacy_output(text_or_result)
    elif isinstance(text_or_result, OperationResult):
        return _normalize_modern_result(text_or_result)
    else:
        return {"accepted": False, "error_category": "unknown"}


def _normalize_legacy_output(output: str) -> dict:
    upper = output.upper().strip()
    if upper.startswith("OK "):
        return {"accepted": True, "error_category": None}
    if upper.startswith("ERR:"):
        return {"accepted": False, "error_category": _classify_error(upper)}
    # Legacy might return multi-line for queries
    return {"accepted": True, "error_category": None}


def _normalize_modern_result(result: OperationResult) -> dict:
    if result.success:
        return {"accepted": True, "error_category": None}
    return {
        "accepted": False,
        "error_category": _classify_error(
            (result.reject_reason or result.message or "").upper()
        ),
    }


def _classify_error(text: str) -> str:
    if "INSUFFICIENT STOCK" in text or "AVAILABLE" in text:
        return "insufficient_stock"
    if "NOT FOUND" in text or "REGISTRY" in text:
        return "invalid_item"
    if "LOCATION" in text or "INVALID LOC" in text:
        return "invalid_location"
    if (
        "QUANTITY" in text
        or "POSITIVE" in text
        or "INTEGER" in text
        or "VALIDATION ERROR" in text
        or "INVALID_INPUT" in text
        or "GT" in text               # Pydantic: greater than
        or "GE" in text               # Pydantic: greater than or equal
        or "INPUT_TYPE" in text
        or "INT_PARSING" in text
    ):
        return "invalid_quantity"
    return "unknown"


# ------------------------------------------------------------------ #
#  Command translation                                                #
# ------------------------------------------------------------------ #

def parse_command_to_modern_request(command: str) -> Optional[Any]:
    """Parse a legacy-style command string into a modern request object.

    Returns a request object or None if the command is a query (not a mutation).
    """
    tokens = command.strip().upper().split()
    if len(tokens) < 2:
        return None

    verb = tokens[0]
    sub = tokens[1] if len(tokens) > 1 else ""

    if verb == "INV" and sub == "RECV" and len(tokens) >= 5:
        return ReceiveRequest(
            item_id=tokens[2],
            quantity=_safe_int(tokens[3]),
            location=tokens[4],
        )
    elif verb == "INV" and sub == "ISSU" and len(tokens) >= 5:
        return IssueRequest(
            item_id=tokens[2],
            quantity=_safe_int(tokens[3]),
            location=tokens[4],
        )
    elif verb == "INV" and sub == "TRNF" and len(tokens) >= 6:
        return TransferRequest(
            item_id=tokens[2],
            quantity=_safe_int(tokens[3]),
            location_from=tokens[4],
            location_to=tokens[5],
        )
    elif verb == "INV" and sub == "ADJT" and len(tokens) >= 4:
        return AdjustRequest(
            item_id=tokens[2],
            new_quantity=_safe_int(tokens[3]),
        )
    return None


def _safe_int(s: str) -> int:
    """Parse integer or return sentinel -99999 for invalid values."""
    try:
        return int(s)
    except (ValueError, TypeError):
        return -99999


def execute_on_modern(engine: ModernEngine, command: str) -> OperationResult:
    """Execute a legacy-style command on the modern engine."""
    tokens = command.strip().upper().split()
    if len(tokens) < 2:
        return OperationResult(success=True, message="QUERY — no state change")

    verb = tokens[0]
    sub = tokens[1] if len(tokens) > 1 else ""

    # Query operations — always succeed
    if verb in ("TXN", "RCN") or (verb == "INV" and sub in ("LIST", "SHOW")):
        return OperationResult(success=True, message="QUERY — no state change")

    try:
        req = parse_command_to_modern_request(command)
        if req is None:
            return OperationResult(success=True, message="QUERY — no state change")

        if isinstance(req, ReceiveRequest):
            return engine.receive(req)
        elif isinstance(req, IssueRequest):
            return engine.issue(req)
        elif isinstance(req, TransferRequest):
            return engine.transfer(req)
        elif isinstance(req, AdjustRequest):
            return engine.adjust(req)
    except ValidationError:
        # Pydantic validation failure (invalid quantity) — record the
        # rejection so the transaction count matches the legacy engine,
        # which records every rejection (R011 + R010 contract).
        op_map = {
            "RECV": OperationType.RECV,
            "ISSU": OperationType.ISSU,
            "TRNF": OperationType.TRNF,
            "ADJT": OperationType.ADJT,
        }
        op = op_map.get(sub)
        if len(tokens) >= 3 and op is not None:
            engine.record_validation_rejection(
                op, tokens[2], "INVALID QUANTITY"
            )
        return OperationResult(
            success=False,
            message="REJECTED: INVALID QUANTITY",
            reject_reason="invalid_quantity",
        )
    except Exception as e:
        # Unexpected engine failure
        return OperationResult(
            success=False,
            message=f"VALIDATION ERROR: {str(e)[:100]}",
            reject_reason="invalid_input",
        )

    return OperationResult(success=True, message="QUERY — no state change")


# ------------------------------------------------------------------ #
#  Differential comparison                                            #
# ------------------------------------------------------------------ #

@dataclass
class OperationDiff:
    command: str
    legacy_output: str
    modern_result: OperationResult
    legacy_normalized: dict
    modern_normalized: dict
    outcome_match: bool
    error_category_match: bool
    legacy_qty_after: Optional[int]
    modern_qty_after: Optional[int]
    qty_match: Optional[bool]
    diverged: bool
    divergence_reason: Optional[str] = None


@dataclass
class ScenarioResult:
    scenario_id: str
    description: str
    dataset_version: str
    operations: list[OperationDiff] = field(default_factory=list)
    diverged: bool = False
    first_divergence_idx: Optional[int] = None
    invariant_violations: list[str] = field(default_factory=list)
    legacy_fingerprint: str = ""
    modern_fingerprint: str = ""
    fingerprints_match: bool = False


@dataclass
class VerificationReport:
    report_id: str
    timestamp: str
    dataset_version: str
    scenario_suite_version: str
    scenarios: list[ScenarioResult] = field(default_factory=list)
    total_scenarios: int = 0
    diverged_scenarios: int = 0
    matched_scenarios: int = 0
    active_mutations: list[str] = field(default_factory=list)
    legacy_fingerprint: str = ""
    modern_fingerprint: str = ""
    fingerprints_match: bool = False
    sha256: str = ""


class DifferentialEngine:
    """Runs differential verification between legacy and modern engines."""

    def __init__(self, fixture_data: list[dict], fixture_version: str = "1.0.0"):
        self.fixture_data = fixture_data
        self.fixture_version = fixture_version

    def _make_engines(self) -> tuple[LegacyEngine, ModernEngine]:
        """Create fresh, identically initialized engine pair."""
        legacy = LegacyEngine()
        legacy.load_fixture(self.fixture_data)
        modern = ModernEngine()
        modern.load_fixture(self.fixture_data)
        return legacy, modern

    def run_command(self, command: str, legacy: LegacyEngine, modern: ModernEngine) -> OperationDiff:
        """Execute one command on both engines and compare results."""
        # Execute on legacy
        legacy_output = legacy.execute(command)

        # Execute on modern
        modern_result = execute_on_modern(modern, command)

        # Normalize
        leg_norm = normalize_outcome(legacy_output)
        mod_norm = normalize_outcome(modern_result)

        # Compare outcomes
        outcome_match = leg_norm["accepted"] == mod_norm["accepted"]
        error_match = leg_norm["error_category"] == mod_norm["error_category"]

        # Compare quantities and location for the affected item
        tokens = command.strip().upper().split()
        item_id = None
        if len(tokens) >= 3 and tokens[0] == "INV" and tokens[1] in ("RECV", "ISSU", "TRNF", "ADJT"):
            item_id = tokens[2]

        leg_qty = None
        mod_qty = None
        qty_match = None
        leg_loc = None
        mod_loc = None
        loc_match = None
        if item_id:
            leg_item = legacy.state.items.get(item_id)
            mod_item = modern.items.get(item_id)
            if leg_item:
                leg_qty = leg_item.quantity
                leg_loc = leg_item.location
            if mod_item:
                mod_qty = mod_item.quantity
                mod_loc = mod_item.location
            if leg_qty is not None and mod_qty is not None:
                qty_match = leg_qty == mod_qty
            if leg_loc is not None and mod_loc is not None:
                loc_match = leg_loc == mod_loc

        # Compare transaction record counts (detects M006)
        leg_tx_count = len(legacy.state.transactions)
        mod_tx_count = len(modern.transactions)
        tx_count_match = leg_tx_count == mod_tx_count

        # Determine divergence
        diverged = not outcome_match
        divergence_reason = None
        if not outcome_match:
            divergence_reason = (
                f"Outcome mismatch: legacy={'accepted' if leg_norm['accepted'] else 'rejected'}, "
                f"modern={'accepted' if mod_norm['accepted'] else 'rejected'}"
            )
        elif qty_match is False:
            diverged = True
            divergence_reason = (
                f"Quantity mismatch: legacy={leg_qty}, modern={mod_qty}"
            )
        elif loc_match is False:
            diverged = True
            divergence_reason = (
                f"Location mismatch: legacy={leg_loc}, modern={mod_loc}"
            )
        elif not tx_count_match:
            diverged = True
            divergence_reason = (
                f"Transaction count mismatch: legacy={leg_tx_count}, modern={mod_tx_count}"
            )
        elif not error_match and not leg_norm["accepted"]:
            # Different error categories — flag as divergence
            diverged = True
            divergence_reason = (
                f"Error category mismatch: legacy={leg_norm['error_category']}, "
                f"modern={mod_norm['error_category']}"
            )

        return OperationDiff(
            command=command,
            legacy_output=legacy_output,
            modern_result=modern_result,
            legacy_normalized=leg_norm,
            modern_normalized=mod_norm,
            outcome_match=outcome_match,
            error_category_match=error_match,
            legacy_qty_after=leg_qty,
            modern_qty_after=mod_qty,
            qty_match=qty_match,
            diverged=diverged,
            divergence_reason=divergence_reason,
        )

    def run_scenario(self, scenario: dict) -> ScenarioResult:
        """Run a full scenario on fresh engine pairs."""
        legacy, modern = self._make_engines()

        result = ScenarioResult(
            scenario_id=scenario["id"],
            description=scenario.get("description", ""),
            dataset_version=self.fixture_version,
        )

        for i, op in enumerate(scenario.get("operations", [])):
            diff = self.run_command(op["command"], legacy, modern)
            result.operations.append(diff)

            if diff.diverged and not result.diverged:
                result.diverged = True
                result.first_divergence_idx = i

        # Check business invariants
        result.invariant_violations = self._check_invariants(legacy, modern)

        # R012: If reconciliation was requested, compare the modern
        # engine's reported accepted count with the legacy engine's
        # actual accepted transaction count (detects M007).
        ran_rcn = any(
            op["command"].strip().upper().startswith("RCN")
            for op in scenario.get("operations", [])
        )
        if ran_rcn:
            leg_ok = sum(
                1 for t in legacy.state.transactions if t.status == "OK"
            )
            mod_rcn = modern.reconcile()
            if mod_rcn.accepted != leg_ok:
                result.invariant_violations.append(
                    f"Reconciliation mismatch: legacy accepted {leg_ok}, "
                    f"modern reports {mod_rcn.accepted}"
                )

        if result.invariant_violations and not result.diverged:
            result.diverged = True
            if result.first_divergence_idx is None:
                result.first_divergence_idx = len(result.operations) - 1

        # Fingerprints
        result.legacy_fingerprint = legacy.snapshot_fingerprint()
        result.modern_fingerprint = modern.snapshot_fingerprint()
        result.fingerprints_match = result.legacy_fingerprint == result.modern_fingerprint

        return result

    def run_scenarios(self, scenarios: list[dict]) -> VerificationReport:
        """Run all scenarios and produce a full verification report."""
        import uuid
        from datetime import datetime
        from ..modern.engine import get_active_mutations

        report = VerificationReport(
            report_id=str(uuid.uuid4())[:8].upper(),
            timestamp=datetime.utcnow().isoformat(),
            dataset_version=self.fixture_version,
            scenario_suite_version="1.0.0",
            active_mutations=list(get_active_mutations()),
        )

        # Compute aggregate fingerprints
        legacy_all, modern_all = self._make_engines()

        for scenario in scenarios:
            sr = self.run_scenario(scenario)
            report.scenarios.append(sr)

        report.total_scenarios = len(report.scenarios)
        report.diverged_scenarios = sum(1 for s in report.scenarios if s.diverged)
        report.matched_scenarios = report.total_scenarios - report.diverged_scenarios

        # Aggregate fingerprint — hash of all scenario fingerprints
        all_legacy_fps = "".join(s.legacy_fingerprint for s in report.scenarios)
        all_modern_fps = "".join(s.modern_fingerprint for s in report.scenarios)
        report.legacy_fingerprint = hashlib.sha256(all_legacy_fps.encode()).hexdigest()[:16]
        report.modern_fingerprint = hashlib.sha256(all_modern_fps.encode()).hexdigest()[:16]
        report.fingerprints_match = report.legacy_fingerprint == report.modern_fingerprint

        # Report SHA-256
        report_data = json.dumps({
            "report_id": report.report_id,
            "timestamp": report.timestamp,
            "total": report.total_scenarios,
            "diverged": report.diverged_scenarios,
            "legacy_fp": report.legacy_fingerprint,
            "modern_fp": report.modern_fingerprint,
        }, sort_keys=True)
        report.sha256 = hashlib.sha256(report_data.encode()).hexdigest()

        return report

    def _check_invariants(
        self, legacy: LegacyEngine, modern: ModernEngine
    ) -> list[str]:
        """Check business invariants across both engines."""
        violations = []

        # PROPERTY A: No negative quantities in modern
        for item in modern.items.values():
            if item.quantity < 0:
                violations.append(
                    f"INVARIANT A VIOLATED: {item.item_id} has negative quantity "
                    f"{item.quantity} in modern engine"
                )

        # PROPERTY A in legacy
        for item in legacy.state.items.values():
            if item.quantity < 0:
                violations.append(
                    f"INVARIANT A VIOLATED: {item.item_id} has negative quantity "
                    f"{item.quantity} in legacy engine"
                )

        # PROPERTY B: Total inventory conservation (all items, same starting point)
        leg_total = sum(i.quantity for i in legacy.state.items.values())
        mod_total = sum(i.quantity for i in modern.items.values())

        # Only flag if transfer was performed and totals differ significantly
        if leg_total != mod_total:
            violations.append(
                f"INVARIANT B POTENTIALLY VIOLATED: total inventory differs — "
                f"legacy={leg_total}, modern={mod_total}"
            )

        return violations
