"""End-to-end API workflow tests.

Uses FastAPI TestClient to exercise every endpoint and every user-facing
workflow without starting a real server. These tests document what works.

Workflows covered:
  W1  Health check
  W2  Legacy terminal: accept + reject + help + list
  W3  Modern engine: receive, issue, transfer, adjust, reconcile
  W4  Modern engine: rejection paths (unknown item, invalid location, insufficient stock)
  W5  Business rules catalogue
  W6  Scenario suite listing
  W7  Clean verification run (25/25 match, no mutations)
  W8  Mutation lifecycle: list → activate → diverge → counterexample → clear → clean
  W9  Mutation allowlist enforcement (invalid IDs rejected with 400)
  W10 Report generation with SHA-256
"""
import json
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_mutations():
    from app.modern.engine import clear_mutations
    clear_mutations()
    yield
    clear_mutations()


# ------------------------------------------------------------------ #
#  W1: Health                                                        #
# ------------------------------------------------------------------ #

def test_w1_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"
    assert body["fixture_version"] == "1.0.0"
    assert body["active_mutations"] == []


# ------------------------------------------------------------------ #
#  W2: Legacy terminal                                               #
# ------------------------------------------------------------------ #

def test_w2_legacy_accepted_command(client):
    res = client.post("/api/legacy/command", json={
        "command": "INV RECV BOLT-M12 100 A1", "reset": True
    })
    assert res.status_code == 200
    body = res.json()
    assert body["command"] == "INV RECV BOLT-M12 100 A1"
    assert body["output"].startswith("OK ")
    assert body["tx_count"] == 1


def test_w2_legacy_rejected_command(client):
    res = client.post("/api/legacy/command", json={
        "command": "INV ISSU BOLT-M12 9999 A1", "reset": True
    })
    assert res.status_code == 200
    body = res.json()
    assert body["output"].startswith("ERR:")
    assert "INSUFFICIENT STOCK" in body["output"]


def test_w2_legacy_help(client):
    res = client.post("/api/legacy/command", json={"command": "HELP"})
    assert res.status_code == 200
    assert "COMMAND REFERENCE" in res.json()["output"]


def test_w2_legacy_list(client):
    res = client.post("/api/legacy/command", json={"command": "INV LIST", "reset": True})
    assert res.status_code == 200
    out = res.json()["output"]
    assert "BOLT-M12" in out
    assert "RECORDS" in out


def test_w2_legacy_unknown_command(client):
    res = client.post("/api/legacy/command", json={"command": "FROBNICATE"})
    assert res.status_code == 200
    assert "UNKNOWN COMMAND" in res.json()["output"]


def test_w2_legacy_reset(client):
    res = client.post("/api/legacy/reset")
    assert res.status_code == 200
    assert "PHANTOM-9000" in res.json()["output"]


def test_w2_legacy_items_endpoint(client):
    res = client.get("/api/legacy/items")
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 15
    ids = {i["item_id"] for i in items}
    assert "BOLT-M12" in ids


# ------------------------------------------------------------------ #
#  W3: Modern engine happy paths                                    #
# ------------------------------------------------------------------ #

def test_w3_modern_receive(client):
    res = client.post("/api/modern/receive", json={
        "item_id": "BOLT-M12", "quantity": 100, "location": "A1"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["quantity_after"] == 600  # 500 + 100


def test_w3_modern_issue(client):
    res = client.post("/api/modern/issue", json={
        "item_id": "BOLT-M12", "quantity": 50, "location": "A1"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["quantity_after"] == 450  # 500 - 50


def test_w3_modern_transfer(client):
    res = client.post("/api/modern/transfer", json={
        "item_id": "BOLT-M12", "quantity": 100,
        "location_from": "A1", "location_to": "B4"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    # R005: quantity conserved
    items = client.get("/api/modern/items").json()["items"]
    bolt = next(i for i in items if i["item_id"] == "BOLT-M12")
    assert bolt["quantity"] == 500


def test_w3_modern_adjust(client):
    res = client.post("/api/modern/adjust", json={
        "item_id": "BOLT-M12", "new_quantity": 250
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["quantity_after"] == 250


def test_w3_modern_reconcile(client):
    client.post("/api/modern/reset")
    client.post("/api/modern/receive", json={
        "item_id": "BOLT-M8", "quantity": 50, "location": "A2"
    })
    client.post("/api/modern/issue", json={
        "item_id": "BOLT-M8", "quantity": 20, "location": "A2"
    })
    res = client.get("/api/modern/reconcile")
    assert res.status_code == 200
    body = res.json()
    assert body["total_transactions"] == 2
    assert body["accepted"] == 2
    assert body["rejected"] == 0
    assert body["status"] == "CLEAN"


def test_w3_modern_items_and_transactions(client):
    client.post("/api/modern/reset")
    res = client.get("/api/modern/items")
    assert res.status_code == 200
    assert len(res.json()["items"]) == 15

    res = client.get("/api/modern/transactions")
    assert res.status_code == 200
    assert res.json()["transactions"] == []


# ------------------------------------------------------------------ #
#  W4: Modern engine rejection paths                                #
# ------------------------------------------------------------------ #

def test_w4_unknown_item_rejected(client):
    res = client.post("/api/modern/issue", json={
        "item_id": "PHANTOM99", "quantity": 10, "location": "A1"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert "NOT FOUND" in body["message"]


def test_w4_invalid_location_rejected(client):
    res = client.post("/api/modern/receive", json={
        "item_id": "BOLT-M12", "quantity": 10, "location": "Z9"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert "LOCATION" in body["message"]


def test_w4_insufficient_stock_rejected(client):
    client.post("/api/modern/reset")
    res = client.post("/api/modern/issue", json={
        "item_id": "BOLT-M12", "quantity": 9999, "location": "A1"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert "INSUFFICIENT" in body["message"]
    # R007: state preserved
    items = client.get("/api/modern/items").json()["items"]
    bolt = next(i for i in items if i["item_id"] == "BOLT-M12")
    assert bolt["quantity"] == 500


def test_w4_zero_quantity_rejected_at_boundary(client):
    """Pydantic gt=0 rejects zero before the engine runs."""
    res = client.post("/api/modern/issue", json={
        "item_id": "BOLT-M12", "quantity": 0, "location": "A1"
    })
    assert res.status_code == 422  # Pydantic validation error


def test_w4_negative_quantity_rejected_at_boundary(client):
    res = client.post("/api/modern/receive", json={
        "item_id": "BOLT-M12", "quantity": -5, "location": "A1"
    })
    assert res.status_code == 422


def test_w4_non_integer_quantity_rejected(client):
    res = client.post("/api/modern/issue", json={
        "item_id": "BOLT-M12", "quantity": "MANY", "location": "A1"
    })
    assert res.status_code == 422


def test_w4_modern_reset(client):
    res = client.post("/api/modern/reset")
    assert res.status_code == 200
    assert res.json()["status"] == "reset"


# ------------------------------------------------------------------ #
#  W5: Business rules                                                #
# ------------------------------------------------------------------ #

def test_w5_rules_catalogue(client):
    res = client.get("/api/rules")
    assert res.status_code == 200
    rules = res.json()["rules"]
    assert len(rules) == 12
    ids = {r["rule_id"] for r in rules}
    assert ids == {f"R{n:03d}" for n in range(1, 13)}
    for r in rules:
        assert r["requirement"].startswith("WHEN")
        assert r["source_file"].startswith("backend/app/legacy")
        assert len(r["associated_tests"]) >= 1
        assert r["review_status"] == "verified"


def test_w5_single_rule(client):
    res = client.get("/api/rules/R001")
    assert res.status_code == 200
    rule = res.json()
    assert "negative" in rule["title"].lower()


def test_w5_unknown_rule_404(client):
    res = client.get("/api/rules/R999")
    assert res.status_code == 404


# ------------------------------------------------------------------ #
#  W6: Scenario suite                                                #
# ------------------------------------------------------------------ #

def test_w6_scenario_listing(client):
    res = client.get("/api/verify/scenarios")
    assert res.status_code == 200
    suite = res.json()
    assert suite["version"] == "1.0.0"
    assert len(suite["scenarios"]) == 26
    first = suite["scenarios"][0]
    assert first["id"] == "S001"
    assert "operations" in first
    assert "rules" in first


# ------------------------------------------------------------------ #
#  W7: Clean verification run                                        #
# ------------------------------------------------------------------ #

def test_w7_clean_verification_all_match(client):
    res = client.post("/api/verify/run", json={"scenario_ids": None, "fresh_engines": True})
    assert res.status_code == 200
    body = res.json()
    assert body["total_scenarios"] == 26
    assert body["matched_scenarios"] == 26
    assert body["diverged_scenarios"] == 0
    assert body["active_mutations"] == []
    assert body["counterexamples"] == []
    for s in body["scenarios"]:
        assert s["diverged"] is False, f"Unexpected divergence in {s['id']}"
        for op in s["operations"]:
            assert op["outcome_match"] is True


def test_w7_selected_scenarios(client):
    res = client.post("/api/verify/run", json={"scenario_ids": ["S001", "S003"]})
    assert res.status_code == 200
    assert res.json()["total_scenarios"] == 2


# ------------------------------------------------------------------ #
#  W8: Mutation lifecycle                                            #
# ------------------------------------------------------------------ #

def test_w8_mutation_list(client):
    res = client.get("/api/mutations/list")
    assert res.status_code == 200
    body = res.json()
    assert len(body["mutations"]) == 7
    ids = {m["id"] for m in body["mutations"]}
    assert ids == {f"M{n:03d}" for n in range(1, 8)}
    for m in body["mutations"]:
        assert m["active"] is False
        assert m["affected_rule"].startswith("R0") or m["affected_rule"] == "R012"
        assert len(m["business_consequence"]) > 20


def test_w8_full_mutation_cycle_m001(client):
    """The signature workflow: activate M001 → verify → counterexample → clear → clean."""
    # 1. Activate
    res = client.post("/api/mutations/activate", json={"mutation_id": "M001"})
    assert res.status_code == 200
    assert res.json()["activated"] == "M001"

    # 2. Health reflects active mutation
    health = client.get("/health").json()
    assert "M001" in health["active_mutations"]

    # 3. Verification detects divergence
    res = client.post("/api/verify/run", json={"scenario_ids": ["S003"]})
    body = res.json()
    assert body["diverged_scenarios"] == 1
    assert body["matched_scenarios"] == 0
    assert "M001" in body["active_mutations"]

    # 4. Counterexample is generated with real content
    assert len(body["counterexamples"]) == 1
    cx = body["counterexamples"][0]
    assert cx["scenario_id"] == "S003"
    assert cx["first_divergent_op"] == "INV ISSU BOLT-M12 9999 A1"
    assert cx["violated_rule"].startswith("R001")
    assert len(cx["reproduction"]) == 4
    assert "negative" in cx["business_impact"].lower()

    # 5. Scenario detail shows the divergent operation
    s003 = next(s for s in body["scenarios"] if s["id"] == "S003")
    assert s003["diverged"] is True
    assert s003["first_divergence_idx"] == 0
    op = s003["operations"][0]
    assert op["legacy_accepted"] is False
    assert op["modern_accepted"] is True  # M001 let the over-issue through

    # 6. Clear mutations
    res = client.post("/api/mutations/clear")
    assert res.status_code == 200
    assert res.json()["active"] == []

    # 7. Clean verification restored
    res = client.post("/api/verify/run", json={"scenario_ids": ["S003"]})
    body = res.json()
    assert body["diverged_scenarios"] == 0
    assert body["counterexamples"] == []


def test_w8_deactivate_single_mutation(client):
    client.post("/api/mutations/activate", json={"mutation_id": "M001"})
    res = client.post("/api/mutations/deactivate", json={"mutation_id": "M001"})
    assert res.status_code == 200
    assert "M001" not in res.json()["active"]
    # Clean again
    body = client.post("/api/verify/run", json={"scenario_ids": ["S003"]}).json()
    assert body["diverged_scenarios"] == 0


# ------------------------------------------------------------------ #
#  W9: Mutation allowlist enforcement                                #
# ------------------------------------------------------------------ #

@pytest.mark.parametrize("bad_id", ["M008", "M999", "EVIL", "", "m001", "M01"])
def test_w9_invalid_mutation_id_rejected(client, bad_id):
    res = client.post("/api/mutations/activate", json={"mutation_id": bad_id})
    assert res.status_code == 400
    assert "not in allowlist" in res.json()["detail"] or "Invalid" in res.json()["detail"]


def test_w9_invalid_mutation_deactivate_rejected(client):
    res = client.post("/api/mutations/deactivate", json={"mutation_id": "M008"})
    assert res.status_code == 400


# ------------------------------------------------------------------ #
#  W10: Report generation                                            #
# ------------------------------------------------------------------ #

def test_w10_report_generation(client):
    res = client.post("/api/report/generate")
    assert res.status_code == 200
    body = res.json()
    assert len(body["report_id"]) == 8
    assert body["total_scenarios"] == 26
    assert body["matched_scenarios"] == 26
    assert body["diverged_scenarios"] == 0
    assert body["rules_count"] == 12
    assert len(body["sha256"]) == 64  # full SHA-256 hex
    assert body["legacy_fingerprint"] != ""
    assert body["modern_fingerprint"] != ""
    assert len(body["known_limitations"]) == 4


def test_w10_report_with_active_mutation(client):
    client.post("/api/mutations/activate", json={"mutation_id": "M001"})
    try:
        res = client.post("/api/report/generate")
        body = res.json()
        assert "M001" in body["active_mutations"]
        assert body["diverged_scenarios"] > 0
    finally:
        client.post("/api/mutations/clear")


# ------------------------------------------------------------------ #
#  W11: Per-visitor session isolation (shared public deployment)     #
# ------------------------------------------------------------------ #

JUDGE_A = {"X-Session-Id": "judge-a-0000000001"}
JUDGE_B = {"X-Session-Id": "judge-b-0000000002"}


def test_w11_mutation_in_one_session_does_not_leak(client):
    client.post("/api/mutations/activate", json={"mutation_id": "M001"}, headers=JUDGE_A)
    try:
        a = client.post("/api/verify/run", json={"scenario_ids": ["S003"]}, headers=JUDGE_A).json()
        b = client.post("/api/verify/run", json={"scenario_ids": ["S003"]}, headers=JUDGE_B).json()
        assert a["diverged_scenarios"] == 1 and a["active_mutations"] == ["M001"]
        assert b["diverged_scenarios"] == 0 and b["active_mutations"] == []
        assert client.get("/api/mutations/list", headers=JUDGE_B).json()["active"] == []
        assert client.get("/health").json()["active_mutations"] == []  # default session untouched
    finally:
        client.post("/api/mutations/clear", headers=JUDGE_A)
    assert client.get("/api/mutations/list", headers=JUDGE_A).json()["active"] == []


def test_w11_terminal_state_is_per_session(client):
    client.post("/api/legacy/reset", headers=JUDGE_A)
    client.post("/api/legacy/reset", headers=JUDGE_B)
    client.post("/api/legacy/command", json={"command": "INV ISSU BOLT-M12 50 A1"}, headers=JUDGE_A)
    qa = {i["item_id"]: i["quantity"] for i in client.get("/api/legacy/items", headers=JUDGE_A).json()["items"]}
    qb = {i["item_id"]: i["quantity"] for i in client.get("/api/legacy/items", headers=JUDGE_B).json()["items"]}
    assert qa["BOLT-M12"] == qb["BOLT-M12"] - 50


def test_w11_malformed_session_id_falls_back_to_default(client):
    res = client.get("/api/mutations/list", headers={"X-Session-Id": "../../etc"})
    assert res.status_code == 200
