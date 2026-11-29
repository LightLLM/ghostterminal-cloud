"""Differential verification tests.

Verifies that the legacy and modern engines produce equivalent outcomes
for all 25 curated scenarios when no mutations are active.
"""
import json
import pytest
from app.modern.engine import clear_mutations
from app.verification.differential import DifferentialEngine


@pytest.fixture(autouse=True)
def no_mutations():
    """Ensure no mutations are active during differential tests."""
    clear_mutations()
    yield
    clear_mutations()


@pytest.fixture
def diff_engine():
    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)
    with open("fixtures/scenarios.json") as f:
        suite = json.load(f)
    return DifferentialEngine(data["items"], data["version"]), suite["scenarios"]


def test_all_scenarios_match(diff_engine):
    """All 25 scenarios must match without mutations active."""
    engine, scenarios = diff_engine
    report = engine.run_scenarios(scenarios)
    diverged = [s.scenario_id for s in report.scenarios if s.diverged]
    assert not diverged, f"Unexpected divergence in scenarios: {diverged}"
    assert report.total_scenarios == 25
    assert report.matched_scenarios == 25


def test_fingerprints_match_on_clean_fixture():
    """Engine fingerprints must match for identical fixture with no operations."""
    from app.legacy.engine import LegacyEngine
    from app.modern.engine import ModernEngine

    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)
    items = data["items"]

    l = LegacyEngine()
    l.load_fixture(items)
    m = ModernEngine()
    m.load_fixture(items)

    assert l.snapshot_fingerprint() == m.snapshot_fingerprint()


def test_mutation_m001_causes_divergence(diff_engine):
    """M001 must cause divergence in scenario S003 (insufficient stock)."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s003 = next(s for s in scenarios if s["id"] == "S003")

    activate_mutation("M001")
    try:
        result = engine.run_scenario(s003)
        assert result.diverged, "M001 must be detected by S003 (insufficient stock)"
    finally:
        deactivate_mutation("M001")


def test_mutation_m002_causes_divergence(diff_engine):
    """M002 must cause divergence in scenario S002 (normal issue)."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s002 = next(s for s in scenarios if s["id"] == "S002")

    activate_mutation("M002")
    try:
        result = engine.run_scenario(s002)
        assert result.diverged, "M002 must be detected by S002 (qty diverges after issue)"
    finally:
        deactivate_mutation("M002")


def test_mutation_m005_causes_divergence(diff_engine):
    """M005 must cause divergence: state changes on rejection."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s017 = next(s for s in scenarios if s["id"] == "S017")

    activate_mutation("M005")
    try:
        result = engine.run_scenario(s017)
        # S017 has a SHOW after the rejection — quantity will differ
        assert result.diverged, "M005 must be detected: state changed after rejection"
    finally:
        deactivate_mutation("M005")


def test_no_negative_quantities_without_mutation(diff_engine):
    """Without mutations, no operation should produce negative inventory."""
    engine, scenarios = diff_engine
    report = engine.run_scenarios(scenarios)
    for sr in report.scenarios:
        assert not sr.invariant_violations, (
            f"Unexpected invariant violation in {sr.scenario_id}: "
            f"{sr.invariant_violations}"
        )


def test_mutation_m001_produces_negative_inventory():
    """M001 allows negative inventory (invariant A violation)."""
    import json
    from app.modern.engine import ModernEngine, activate_mutation, deactivate_mutation
    from app.modern.models import IssueRequest

    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)

    activate_mutation("M001")
    try:
        m = ModernEngine()
        m.load_fixture(data["items"])
        result = m.issue(IssueRequest(item_id="BOLT-M12", quantity=9999, location="A1"))
        assert result.success, "M001 should allow the issue"
        item = m.items["BOLT-M12"]
        assert item.quantity < 0, f"M001 must result in negative qty: {item.quantity}"
    finally:
        deactivate_mutation("M001")
