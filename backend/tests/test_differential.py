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
    """All 26 scenarios must match without mutations active."""
    engine, scenarios = diff_engine
    report = engine.run_scenarios(scenarios)
    diverged = [s.scenario_id for s in report.scenarios if s.diverged]
    assert not diverged, f"Unexpected divergence in scenarios: {diverged}"
    assert report.total_scenarios == 26
    assert report.matched_scenarios == 26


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


def test_mutation_m003_causes_divergence(diff_engine):
    """M003 must cause divergence: quantity off by one after issue."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s002 = next(s for s in scenarios if s["id"] == "S002")

    activate_mutation("M003")
    try:
        result = engine.run_scenario(s002)
        assert result.diverged, "M003 must be detected by S002 (off-by-one quantity)"
        div = result.operations[0]
        assert div.legacy_qty_after == 450
        assert div.modern_qty_after == 451
    finally:
        deactivate_mutation("M003")


def test_mutation_m004_causes_divergence(diff_engine):
    """M004 must cause divergence: item location not updated by transfer."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s014 = next(s for s in scenarios if s["id"] == "S014")

    activate_mutation("M004")
    try:
        result = engine.run_scenario(s014)
        assert result.diverged, "M004 must be detected by S014 (location mismatch)"
    finally:
        deactivate_mutation("M004")


def test_mutation_m006_causes_divergence(diff_engine):
    """M006 must cause divergence: duplicate transaction not recorded."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s026 = next(s for s in scenarios if s["id"] == "S026")

    activate_mutation("M006")
    try:
        result = engine.run_scenario(s026)
        assert result.diverged, "M006 must be detected by S026 (transaction count mismatch)"
        assert result.first_divergence_idx == 1
    finally:
        deactivate_mutation("M006")


def test_mutation_m007_causes_divergence(diff_engine):
    """M007 must cause divergence: reconciliation omits an accepted transaction."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    engine, scenarios = diff_engine
    s019 = next(s for s in scenarios if s["id"] == "S019")

    activate_mutation("M007")
    try:
        result = engine.run_scenario(s019)
        assert result.diverged, "M007 must be detected by S019 (reconciliation mismatch)"
        assert any("Reconciliation mismatch" in v for v in result.invariant_violations)
    finally:
        deactivate_mutation("M007")


def test_all_seven_mutations_detected(diff_engine):
    """Every mutation M001–M007 must be detected by its designated scenario."""
    from app.modern.engine import activate_mutation, deactivate_mutation
    from app.verification.mutation_lab import MUTATIONS

    engine, scenarios = diff_engine
    by_id = {s["id"]: s for s in scenarios}

    for mid, spec in MUTATIONS.items():
        activate_mutation(mid)
        try:
            for sid in spec.detected_by_scenarios:
                result = engine.run_scenario(by_id[sid])
                assert result.diverged, (
                    f"{mid} must be detected by {sid}"
                )
        finally:
            deactivate_mutation(mid)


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
