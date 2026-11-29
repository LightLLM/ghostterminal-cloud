"""Property-based tests using Hypothesis.

Properties A through G from the GhostTerminal specification.
"""
import json
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from app.legacy.engine import LegacyEngine, VALID_LOCATIONS
from app.modern.engine import ModernEngine, clear_mutations
from app.modern.models import IssueRequest, ReceiveRequest, TransferRequest
from app.verification.differential import execute_on_modern, normalize_outcome


@pytest.fixture(autouse=True)
def no_mutations():
    clear_mutations()
    yield
    clear_mutations()


with open("fixtures/inventory_baseline.json") as f:
    _FIXTURE = json.load(f)
_ITEMS = _FIXTURE["items"]
_ITEM_IDS = [item["item_id"] for item in _ITEMS]


def fresh_legacy() -> LegacyEngine:
    e = LegacyEngine()
    e.load_fixture(_ITEMS)
    return e


def fresh_modern() -> ModernEngine:
    m = ModernEngine()
    m.load_fixture(_ITEMS)
    return m


# ------------------------------------------------------------------ #
#  PROPERTY A: Accepted operations never produce negative inventory   #
# ------------------------------------------------------------------ #

@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=10000),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_a_no_negative_modern(item_id, qty, loc):
    """PROPERTY A: Modern engine never creates negative inventory (without mutations)."""
    m = fresh_modern()
    m.issue(IssueRequest(item_id=item_id, quantity=qty, location=loc))
    for item in m.items.values():
        assert item.quantity >= 0, (
            f"Negative quantity after issue: {item.item_id}={item.quantity}, "
            f"issued {qty} from {item_id}"
        )


@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=10000),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_a_no_negative_legacy(item_id, qty, loc):
    """PROPERTY A: Legacy engine never creates negative inventory."""
    e = fresh_legacy()
    e.execute(f"INV ISSU {item_id} {qty} {loc}")
    for item in e.state.items.values():
        assert item.quantity >= 0, (
            f"Negative quantity after issue: {item.item_id}={item.quantity}"
        )


# ------------------------------------------------------------------ #
#  PROPERTY B: Internal transfers conserve total inventory            #
# ------------------------------------------------------------------ #

@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=500),
    loc_from=st.sampled_from(sorted(VALID_LOCATIONS)),
    loc_to=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_b_transfer_conserves_legacy(item_id, qty, loc_from, loc_to):
    """PROPERTY B: Legacy transfer does not change total quantity."""
    e = fresh_legacy()
    total_before = sum(i.quantity for i in e.state.items.values())
    e.execute(f"INV TRNF {item_id} {qty} {loc_from} {loc_to}")
    total_after = sum(i.quantity for i in e.state.items.values())
    assert total_before == total_after, (
        f"Transfer changed total: {total_before} → {total_after}"
    )


@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=500),
    loc_from=st.sampled_from(sorted(VALID_LOCATIONS)),
    loc_to=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_b_transfer_conserves_modern(item_id, qty, loc_from, loc_to):
    """PROPERTY B: Modern transfer does not change total quantity."""
    m = fresh_modern()
    total_before = sum(i.quantity for i in m.items.values())
    m.transfer(TransferRequest(item_id=item_id, quantity=qty,
                               location_from=loc_from, location_to=loc_to))
    total_after = sum(i.quantity for i in m.items.values())
    assert total_before == total_after


# ------------------------------------------------------------------ #
#  PROPERTY C: Rejected operations preserve state                     #
# ------------------------------------------------------------------ #

@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=99999),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_c_rejection_preserves_state_legacy(item_id, qty, loc):
    """PROPERTY C: Rejected legacy operations leave all quantities unchanged."""
    e = fresh_legacy()
    snapshot = {k: v.quantity for k, v in e.state.items.items()}
    out = e.execute(f"INV ISSU {item_id} {qty} {loc}")
    if out.startswith("ERR:"):
        after = {k: v.quantity for k, v in e.state.items.items()}
        assert snapshot == after, f"State changed after rejection: {item_id} {qty}"


@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=99999),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_c_rejection_preserves_state_modern(item_id, qty, loc):
    """PROPERTY C: Rejected modern operations leave all quantities unchanged."""
    m = fresh_modern()
    snapshot = {k: v.quantity for k, v in m.items.items()}
    result = m.issue(IssueRequest(item_id=item_id, quantity=qty, location=loc))
    if not result.success:
        after = {k: v.quantity for k, v in m.items.items()}
        assert snapshot == after, f"State changed after rejection: {item_id} {qty}"


# ------------------------------------------------------------------ #
#  PROPERTY D: Deterministic replay produces equivalent results       #
# ------------------------------------------------------------------ #

@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=200),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=50)
def test_property_d_deterministic_replay_recv(item_id, qty, loc):
    """PROPERTY D: Same operation on same initial state produces same result."""
    # Run twice on independent instances
    m1 = fresh_modern()
    m2 = fresh_modern()
    r1 = m1.receive(ReceiveRequest(item_id=item_id, quantity=qty, location=loc))
    r2 = m2.receive(ReceiveRequest(item_id=item_id, quantity=qty, location=loc))
    assert r1.success == r2.success
    assert m1.items[item_id].quantity == m2.items[item_id].quantity


# ------------------------------------------------------------------ #
#  PROPERTY G: Both engines agree on outcome for valid operations     #
# ------------------------------------------------------------------ #

@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=10000),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_g_engines_agree_on_issue(item_id, qty, loc):
    """PROPERTY G: Legacy and modern agree on ISSU outcome."""
    e = fresh_legacy()
    m = fresh_modern()
    legacy_out = e.execute(f"INV ISSU {item_id} {qty} {loc}")
    modern_result = execute_on_modern(m, f"INV ISSU {item_id} {qty} {loc}")
    leg_norm = normalize_outcome(legacy_out)
    mod_norm = normalize_outcome(modern_result)
    assert leg_norm["accepted"] == mod_norm["accepted"], (
        f"Engines disagree on ISSU {item_id} {qty}: "
        f"legacy={leg_norm}, modern={mod_norm}"
    )


@given(
    item_id=st.sampled_from(_ITEM_IDS),
    qty=st.integers(min_value=1, max_value=10000),
    loc=st.sampled_from(sorted(VALID_LOCATIONS)),
)
@settings(max_examples=100)
def test_property_g_engines_agree_on_recv(item_id, qty, loc):
    """PROPERTY G: Legacy and modern agree on RECV outcome."""
    e = fresh_legacy()
    m = fresh_modern()
    legacy_out = e.execute(f"INV RECV {item_id} {qty} {loc}")
    modern_result = execute_on_modern(m, f"INV RECV {item_id} {qty} {loc}")
    leg_norm = normalize_outcome(legacy_out)
    mod_norm = normalize_outcome(modern_result)
    assert leg_norm["accepted"] == mod_norm["accepted"], (
        f"Engines disagree on RECV {item_id} {qty}: "
        f"legacy={leg_norm}, modern={mod_norm}"
    )
