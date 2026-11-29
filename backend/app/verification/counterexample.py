"""Counterexample Engine — generates clear explanations for detected divergences.

Deterministic templates — no runtime LLM.
"""
from dataclasses import dataclass
from typing import Optional

from .differential import OperationDiff, ScenarioResult


@dataclass
class Counterexample:
    scenario_id: str
    initial_state: dict
    first_divergent_op_index: int
    first_divergent_op: str
    legacy_result: str
    modern_result: str
    before_state: Optional[dict]
    after_state: Optional[dict]
    field_differences: list[dict]
    violated_rule: Optional[str]
    reproduction: list[str]
    business_impact: str
    explanation: str


def explain_divergence(scenario: ScenarioResult) -> Optional[Counterexample]:
    """Build a counterexample explanation from a diverged scenario result."""
    if not scenario.diverged or scenario.first_divergence_idx is None:
        return None

    idx = scenario.first_divergence_idx
    diff: OperationDiff = scenario.operations[idx]

    # Extract item quantity difference
    field_diffs = []
    if diff.legacy_qty_after is not None and diff.modern_qty_after is not None:
        if diff.legacy_qty_after != diff.modern_qty_after:
            field_diffs.append({
                "field": "quantity",
                "legacy_value": diff.legacy_qty_after,
                "modern_value": diff.modern_qty_after,
                "difference": diff.modern_qty_after - diff.legacy_qty_after,
            })

    # Identify violated rule from the divergence pattern
    violated_rule = _infer_violated_rule(diff)

    # Reproduction instructions
    reproduction = [
        "1. Load dataset inventory_baseline.json (v1.0.0) into fresh engines.",
        f"2. Execute operations 1..{idx} of scenario {scenario.scenario_id} (they match).",
        f"3. Execute: {diff.command}",
        "4. Compare accepted/rejected outcome and item quantity between engines.",
    ]

    explanation = _build_explanation(diff, scenario, violated_rule)

    return Counterexample(
        scenario_id=scenario.scenario_id,
        initial_state={"dataset": "inventory_baseline.json", "version": scenario.dataset_version},
        first_divergent_op_index=idx,
        first_divergent_op=diff.command,
        legacy_result=diff.legacy_output.strip().splitlines()[0] if diff.legacy_output else "N/A",
        modern_result=_result_summary(diff.modern_result),
        before_state=None,
        after_state={
            "legacy_quantity": diff.legacy_qty_after,
            "modern_quantity": diff.modern_qty_after,
        },
        field_differences=field_diffs,
        violated_rule=violated_rule,
        reproduction=reproduction,
        business_impact=_business_impact(violated_rule, diff),
        explanation=explanation,
    )


def _result_summary(result) -> str:
    if hasattr(result, "success"):
        status = "ACCEPTED" if result.success else "REJECTED"
        msg = getattr(result, "message", "")
        return f"{status} — {msg}"
    return str(result)


def _infer_violated_rule(diff: OperationDiff) -> str:
    """Infer which business rule is violated from the divergence pattern."""
    if not diff.outcome_match and diff.legacy_normalized.get("accepted") is False:
        # Legacy rejected, modern accepted
        cat = diff.legacy_normalized.get("error_category")
        if cat == "insufficient_stock":
            return "R001"
        if cat == "invalid_item":
            return "R002"
        if cat == "invalid_location":
            return "R004"
        if cat == "invalid_quantity":
            return "R011"
    if diff.qty_match is False:
        # Quantity differs after both accepted
        if diff.modern_qty_after > diff.legacy_qty_after:
            return "R009 (issuing does not decrease correctly)" if "ISSU" in diff.command.upper() else "R008"
        return "R008 (receiving does not increase correctly)" if "RECV" in diff.command.upper() else "R009"
    return "UNKNOWN — investigate"


def _business_impact(violated_rule: str, diff: OperationDiff) -> str:
    impacts = {
        "R001": (
            "The modern application could record inventory that does not physically exist, "
            "allowing stock to go negative and shipments to be promised that cannot be fulfilled."
        ),
        "R002": "Operations against phantom items could corrupt the inventory registry.",
        "R004": "Goods could be tracked to non-existent storage locations.",
        "R011": "Malformed quantities could enter the ledger, breaking downstream reporting.",
        "R009 (issuing does not decrease correctly)": (
            "Every shipment would inflate the stock count, invalidating the inventory "
            "and causing reorder logic to permanently under-trigger."
        ),
        "R008 (receiving does not increase correctly)": (
            "Received goods would vanish from the system, causing stockouts and "
            "unjustified re-purchasing."
        ),
    }
    return impacts.get(violated_rule, "Unknown operational impact — requires investigation.")


def _build_explanation(diff: OperationDiff, scenario: ScenarioResult, violated_rule: str) -> str:
    leg_acc = "accepted" if diff.legacy_normalized.get("accepted") else "rejected"
    mod_acc = "accepted" if diff.modern_normalized.get("accepted") else "rejected"

    parts = [
        f"Scenario {scenario.scenario_id} diverged at operation {diff.first_divergent_op_index + 1 if hasattr(diff, 'first_divergent_op_index') else ''}: '{diff.command}'.",
        f"Legacy engine: {leg_acc}",
        f"Modern engine: {mod_acc}",
    ]

    if diff.legacy_qty_after is not None and diff.modern_qty_after is not None:
        if diff.legacy_qty_after != diff.modern_qty_after:
            parts.append(
                f"Quantity after: legacy={diff.legacy_qty_after}, modern={diff.modern_qty_after} "
                f"(difference {diff.modern_qty_after - diff.legacy_qty_after:+d})"
            )

    if diff.legacy_normalized.get("accepted") is False and diff.modern_normalized.get("accepted"):
        parts.append(
            "The legacy system rejected this operation because it violates business rule "
            f"{violated_rule}. The modern implementation accepted it, meaning the "
            "modernization lost this business rule."
        )

    return " ".join(parts)
