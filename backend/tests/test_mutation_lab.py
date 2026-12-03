"""Mutation laboratory tests.

Verifies that each mutation:
1. Affects actual execution (not just metadata)
2. Is detected by its designated verification scenarios
3. Can be cleanly activated and deactivated
4. Does not affect the legacy reference engine
"""
import json
import pytest
from app.modern.engine import ModernEngine, clear_mutations, get_active_mutations
from app.modern.models import IssueRequest, ReceiveRequest, TransferRequest
from app.verification.mutation_lab import MutationLab, MUTATIONS


@pytest.fixture(autouse=True)
def reset_mutations():
    clear_mutations()
    yield
    clear_mutations()


@pytest.fixture
def lab():
    return MutationLab()


@pytest.fixture
def modern_with_fixtures():
    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)
    m = ModernEngine()
    m.load_fixture(data["items"])
    return m


def test_all_mutations_are_in_allowlist(lab):
    """All mutations in MUTATIONS dict are on the allowlist."""
    for mid in MUTATIONS:
        assert mid in MutationLab.ALLOWED_MUTATIONS


def test_mutation_activation_deactivation(lab):
    assert lab.activate("M001") is True
    assert "M001" in get_active_mutations()
    assert lab.deactivate("M001") is True
    assert "M001" not in get_active_mutations()


def test_invalid_mutation_rejected(lab):
    assert lab.activate("M999") is False
    assert lab.activate("EVIL") is False
    assert lab.activate("") is False


def test_clear_all_mutations(lab):
    lab.activate("M001")
    lab.activate("M002")
    lab.clear_all()
    assert get_active_mutations() == set()


# ------------------------------------------------------------------ #
#  M001: Remove insufficient-stock protection                         #
# ------------------------------------------------------------------ #

def test_m001_allows_negative_stock(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M001")
    m = modern_with_fixtures
    result = m.issue(IssueRequest(item_id="BOLT-M12", quantity=9999, location="A1"))
    assert result.success, "M001 should allow over-issue"
    assert m.items["BOLT-M12"].quantity < 0, "M001 must result in negative quantity"


def test_m001_does_not_affect_legacy():
    """Legacy engine is never modified by M001."""
    from app.modern.engine import activate_mutation
    from app.legacy.engine import LegacyEngine

    activate_mutation("M001")
    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)
    e = LegacyEngine()
    e.load_fixture(data["items"])
    out = e.execute("INV ISSU BOLT-M12 9999 A1")
    assert out.startswith("ERR:"), "Legacy must still reject over-issue even with M001 active"


# ------------------------------------------------------------------ #
#  M002: Reverse quantity validation                                   #
# ------------------------------------------------------------------ #

def test_m002_adds_instead_of_subtracts(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M002")
    m = modern_with_fixtures
    before = m.items["BOLT-M12"].quantity  # 500
    m.issue(IssueRequest(item_id="BOLT-M12", quantity=50, location="A1"))
    after = m.items["BOLT-M12"].quantity
    assert after > before, f"M002 must add instead of subtract: {before} → {after}"


# ------------------------------------------------------------------ #
#  M003: Off-by-one decrement                                         #
# ------------------------------------------------------------------ #

def test_m003_off_by_one(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M003")
    m = modern_with_fixtures
    before = m.items["BOLT-M12"].quantity  # 500
    m.issue(IssueRequest(item_id="BOLT-M12", quantity=50, location="A1"))
    after = m.items["BOLT-M12"].quantity
    expected_correct = before - 50
    expected_mutated = before - 49
    assert after == expected_mutated, (
        f"M003 off-by-one: expected {expected_mutated}, got {after}"
    )
    assert after != expected_correct, "M003 should not produce correct result"


# ------------------------------------------------------------------ #
#  M005: Modify state after rejection                                 #
# ------------------------------------------------------------------ #

def test_m005_modifies_state_on_rejection(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M005")
    m = modern_with_fixtures
    before = m.items["BOLT-M12"].quantity  # 500
    result = m.issue(IssueRequest(item_id="BOLT-M12", quantity=9999, location="A1"))
    # Rejection is recorded
    assert not result.success
    # But M005 silently decrements
    after = m.items["BOLT-M12"].quantity
    assert after == before - 1, (
        f"M005 must silently decrement on rejection: {before} → {after}"
    )


# ------------------------------------------------------------------ #
#  M004: Transfer does not update location                            #
# ------------------------------------------------------------------ #

def test_m004_location_not_updated(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M004")
    m = modern_with_fixtures
    result = m.transfer(TransferRequest(
        item_id="BOLT-M12", quantity=100, location_from="A1", location_to="B4"
    ))
    assert result.success, "M004 should still accept the transfer"
    # Quantity conserved...
    assert m.items["BOLT-M12"].quantity == 500
    # ...but the location was never updated (source never released)
    assert m.items["BOLT-M12"].location == "A1", (
        "M004 must leave the item at the source location"
    )


def test_m004_clean_engine_updates_location(modern_with_fixtures):
    """Without M004, transfer updates the location (regression guard)."""
    m = modern_with_fixtures
    m.transfer(TransferRequest(
        item_id="BOLT-M12", quantity=100, location_from="A1", location_to="B4"
    ))
    assert m.items["BOLT-M12"].location == "B4"
    assert m.items["BOLT-M12"].quantity == 500


# ------------------------------------------------------------------ #
#  M006: Duplicate transaction not recorded                            #
# ------------------------------------------------------------------ #

def test_m006_duplicate_not_recorded(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M006")
    m = modern_with_fixtures
    r1 = m.receive(ReceiveRequest(item_id="BRNG-608", quantity=10, location="B1"))
    r2 = m.receive(ReceiveRequest(item_id="BRNG-608", quantity=10, location="B1"))
    # Both accepted, both incremented stock twice
    assert r1.success and r2.success
    assert m.items["BRNG-608"].quantity == 170
    # But only ONE transaction was recorded
    assert len(m.transactions) == 1, (
        f"M006 must skip the duplicate record: got {len(m.transactions)} transactions"
    )
    assert r1.tx_id == r2.tx_id


def test_m006_clean_engine_records_both(modern_with_fixtures):
    """Without M006, both duplicates are recorded (regression guard)."""
    m = modern_with_fixtures
    r1 = m.receive(ReceiveRequest(item_id="BRNG-608", quantity=10, location="B1"))
    r2 = m.receive(ReceiveRequest(item_id="BRNG-608", quantity=10, location="B1"))
    assert len(m.transactions) == 2
    assert r1.tx_id != r2.tx_id


# ------------------------------------------------------------------ #
#  M007: Exclude transaction from reconciliation                      #
# ------------------------------------------------------------------ #

def test_m007_undercounts_reconciliation(modern_with_fixtures):
    from app.modern.engine import activate_mutation
    activate_mutation("M007")
    m = modern_with_fixtures
    m.receive(ReceiveRequest(item_id="BOLT-M8", quantity=50, location="A2"))
    m.issue(IssueRequest(item_id="BOLT-M8", quantity=20, location="A2"))
    rcn = m.reconcile()
    # Without M007: accepted=2, with M007: accepted=1
    assert rcn.accepted < 2, (
        f"M007 must undercount accepted transactions: got {rcn.accepted}"
    )
    assert len(rcn.anomalies) > 0, "M007 must report anomaly"


# ------------------------------------------------------------------ #
#  Mutation isolation                                                 #
# ------------------------------------------------------------------ #

def test_mutations_do_not_persist_between_instances():
    """Mutations activated in one test do not bleed into fresh engines."""
    from app.modern.engine import activate_mutation, deactivate_mutation

    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)

    # Activate M001, verify it works
    activate_mutation("M001")
    m1 = ModernEngine()
    m1.load_fixture(data["items"])
    r1 = m1.issue(IssueRequest(item_id="BOLT-M12", quantity=9999, location="A1"))
    assert r1.success, "M001 active should allow over-issue"

    # Deactivate, verify new engine behaves correctly
    deactivate_mutation("M001")
    m2 = ModernEngine()
    m2.load_fixture(data["items"])
    r2 = m2.issue(IssueRequest(item_id="BOLT-M12", quantity=9999, location="A1"))
    assert not r2.success, "M001 deactivated should reject over-issue"
