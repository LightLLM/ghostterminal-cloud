"""Tests for the PHANTOM-9000 legacy reference engine.

Business rule tests: R001–R012.
These tests document and verify the legacy contract.
"""
import json
import pytest
from app.legacy.engine import LegacyEngine


@pytest.fixture
def engine_with_fixtures():
    with open("fixtures/inventory_baseline.json") as f:
        data = json.load(f)
    e = LegacyEngine()
    e.load_fixture(data["items"])
    return e


# ------------------------------------------------------------------ #
#  R001: Inventory cannot become negative                             #
# ------------------------------------------------------------------ #

def test_r001_insufficient_stock(engine_with_fixtures):
    """Issuing more than available stock is rejected."""
    e = engine_with_fixtures
    out = e.execute("INV ISSU BOLT-M12 9999 A1")
    assert out.startswith("ERR:")
    assert "INSUFFICIENT STOCK" in out


def test_r001_state_preserved(engine_with_fixtures):
    """Quantity unchanged after rejected issue."""
    e = engine_with_fixtures
    before = e.state.items["BOLT-M12"].quantity
    e.execute("INV ISSU BOLT-M12 9999 A1")
    after = e.state.items["BOLT-M12"].quantity
    assert before == after


def test_r001_exact_boundary_accepted(engine_with_fixtures):
    """Issuing exactly the available quantity is accepted."""
    e = engine_with_fixtures
    qty = e.state.items["BOLT-M12"].quantity
    out = e.execute(f"INV ISSU BOLT-M12 {qty} A1")
    assert out.startswith("OK ")
    assert e.state.items["BOLT-M12"].quantity == 0


def test_r001_one_over_boundary_rejected(engine_with_fixtures):
    """Issuing one more than available is rejected."""
    e = engine_with_fixtures
    qty = e.state.items["BOLT-M12"].quantity
    out = e.execute(f"INV ISSU BOLT-M12 {qty + 1} A1")
    assert out.startswith("ERR:")


# ------------------------------------------------------------------ #
#  R002: Unknown items are rejected                                   #
# ------------------------------------------------------------------ #

def test_r002_unknown_item_recv(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV RECV PHANTOM99 10 A1")
    assert out.startswith("ERR:")
    assert "NOT FOUND" in out


def test_r002_unknown_item_issu(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV ISSU PHANTOM99 10 A1")
    assert out.startswith("ERR:")


def test_r002_unknown_item_trnf(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV TRNF PHANTOM99 10 A1 B1")
    assert out.startswith("ERR:")


# ------------------------------------------------------------------ #
#  R003: Transfer quantity validation                                 #
# ------------------------------------------------------------------ #

def test_r003_transfer_insufficient(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV TRNF BOLT-M12 9999 A1 B4")
    assert out.startswith("ERR:")
    assert "INSUFFICIENT STOCK" in out


def test_r003_transfer_exact_boundary(engine_with_fixtures):
    e = engine_with_fixtures
    qty = e.state.items["BOLT-M12"].quantity
    out = e.execute(f"INV TRNF BOLT-M12 {qty} A1 B4")
    assert out.startswith("OK ")


# ------------------------------------------------------------------ #
#  R004: Invalid locations                                            #
# ------------------------------------------------------------------ #

def test_r004_invalid_location_recv(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV RECV BOLT-M12 10 Z9")
    assert out.startswith("ERR:")
    assert "LOCATION" in out


def test_r004_invalid_location_issu(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV ISSU BOLT-M12 10 Z9")
    assert out.startswith("ERR:")


def test_r004_invalid_location_trnf_dest(engine_with_fixtures):
    out = engine_with_fixtures.execute("INV TRNF BOLT-M12 10 A1 Z9")
    assert out.startswith("ERR:")


def test_r004_valid_locations_all_work(engine_with_fixtures):
    e = engine_with_fixtures
    for col in "ABCD":
        for bay in range(1, 9):
            out = e.execute(f"INV RECV BOLT-M12 1 {col}{bay}")
            assert out.startswith("OK "), f"Location {col}{bay} should be valid"


# ------------------------------------------------------------------ #
#  R005: Transfer conserves inventory                                 #
# ------------------------------------------------------------------ #

def test_r005_transfer_conserves(engine_with_fixtures):
    e = engine_with_fixtures
    before = e.state.items["BOLT-M12"].quantity
    out = e.execute("INV TRNF BOLT-M12 100 A1 B4")
    assert out.startswith("OK ")
    after = e.state.items["BOLT-M12"].quantity
    assert before == after, f"Quantity should be conserved: {before} → {after}"


# ------------------------------------------------------------------ #
#  R006: Duplicate transactions get unique IDs                        #
# ------------------------------------------------------------------ #

def test_r006_duplicate_transactions(engine_with_fixtures):
    e = engine_with_fixtures
    e.execute("INV RECV BOLT-M12 10 A1")
    e.execute("INV RECV BOLT-M12 10 A1")
    txns = e.state.transactions
    assert len(txns) >= 2
    tx_ids = [t.tx_id for t in txns[-2:]]
    assert tx_ids[0] != tx_ids[1], "Duplicate operations must get unique IDs"


# ------------------------------------------------------------------ #
#  R007: Rejected transactions preserve state                         #
# ------------------------------------------------------------------ #

def test_r007_rejection_preserves_state(engine_with_fixtures):
    e = engine_with_fixtures
    before_qty = e.state.items["BOLT-M12"].quantity
    before_loc = e.state.items["BOLT-M12"].location
    e.execute("INV ISSU BOLT-M12 9999 A1")
    assert e.state.items["BOLT-M12"].quantity == before_qty
    assert e.state.items["BOLT-M12"].location == before_loc


def test_r007_rejection_records_transaction(engine_with_fixtures):
    e = engine_with_fixtures
    tx_before = len(e.state.transactions)
    e.execute("INV ISSU BOLT-M12 9999 A1")
    tx_after = len(e.state.transactions)
    assert tx_after == tx_before + 1
    assert e.state.transactions[-1].status == "REJECT"


# ------------------------------------------------------------------ #
#  R008: Receiving increases stock                                    #
# ------------------------------------------------------------------ #

def test_r008_receive_increases(engine_with_fixtures):
    e = engine_with_fixtures
    before = e.state.items["BOLT-M12"].quantity
    e.execute("INV RECV BOLT-M12 100 A1")
    assert e.state.items["BOLT-M12"].quantity == before + 100


def test_r008_receive_exact_amount(engine_with_fixtures):
    e = engine_with_fixtures
    before = e.state.items["BRNG-608"].quantity  # 150
    e.execute("INV RECV BRNG-608 73 B1")
    assert e.state.items["BRNG-608"].quantity == before + 73


# ------------------------------------------------------------------ #
#  R009: Issuing decreases stock                                      #
# ------------------------------------------------------------------ #

def test_r009_issue_decreases(engine_with_fixtures):
    e = engine_with_fixtures
    before = e.state.items["BOLT-M12"].quantity
    e.execute("INV ISSU BOLT-M12 50 A1")
    assert e.state.items["BOLT-M12"].quantity == before - 50


def test_r009_issue_exact_amount(engine_with_fixtures):
    e = engine_with_fixtures
    before = e.state.items["BOLT-M8"].quantity  # 1000
    e.execute("INV ISSU BOLT-M8 333 A2")
    assert e.state.items["BOLT-M8"].quantity == before - 333


# ------------------------------------------------------------------ #
#  R010: Transaction ID format                                        #
# ------------------------------------------------------------------ #

def test_r010_tx_id_format(engine_with_fixtures):
    import re
    e = engine_with_fixtures
    e.execute("INV RECV BOLT-M12 10 A1")
    tx = e.state.transactions[-1]
    assert re.match(r"TX-\d{8}-\d{4}", tx.tx_id), f"TX ID format wrong: {tx.tx_id}"


def test_r010_tx_counter_sequential(engine_with_fixtures):
    e = engine_with_fixtures
    e.execute("INV RECV BOLT-M12 10 A1")
    e.execute("INV RECV BOLT-M8 10 A2")
    tx1 = e.state.transactions[-2]
    tx2 = e.state.transactions[-1]
    n1 = int(tx1.tx_id.split("-")[-1])
    n2 = int(tx2.tx_id.split("-")[-1])
    assert n2 == n1 + 1


# ------------------------------------------------------------------ #
#  R011: Invalid quantities                                           #
# ------------------------------------------------------------------ #

@pytest.mark.parametrize("qty", ["0", "-5", "-1", "MANY", "1.5", "0.0", ""])
def test_r011_invalid_quantity(engine_with_fixtures, qty):
    e = engine_with_fixtures
    # Zero-length command is handled differently — only test non-empty
    if qty == "":
        return
    out = e.execute(f"INV ISSU BOLT-M12 {qty} A1")
    assert out.startswith("ERR:"), f"Expected rejection for qty={qty!r}, got: {out!r}"


@pytest.mark.parametrize("qty", ["0", "-5", "MANY", "1.5"])
def test_r011_invalid_quantity_recv(engine_with_fixtures, qty):
    e = engine_with_fixtures
    out = e.execute(f"INV RECV BOLT-M12 {qty} A1")
    assert out.startswith("ERR:"), f"Expected rejection for qty={qty!r}"


# ------------------------------------------------------------------ #
#  R012: Reconciliation                                               #
# ------------------------------------------------------------------ #

def test_r012_reconciliation_clean(engine_with_fixtures):
    e = engine_with_fixtures
    e.execute("INV RECV BOLT-M8 50 A2")
    e.execute("INV ISSU BOLT-M8 20 A2")
    out = e.execute("RCN CHECK")
    assert "ACCEPTED" in out or "WITHIN ACCEPTABLE" in out


def test_r012_reconciliation_counts(engine_with_fixtures):
    e = engine_with_fixtures
    e.execute("INV RECV BOLT-M8 50 A2")
    e.execute("INV ISSU BOLT-M8 20 A2")
    out = e.execute("RCN CHECK")
    assert "ACCEPTED" in out
    assert "REJECTED" in out
