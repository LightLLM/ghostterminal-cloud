"""Soul Scanner — Business Rule Catalogue.

Each rule is extracted from actual legacy source code and traced to
source file, function, tests and Kiro requirements.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BusinessRule:
    rule_id: str
    title: str
    requirement: str
    source_file: str
    source_function: str
    source_lines: str
    preconditions: list[str]
    expected_result: str
    failure_behaviour: str
    state_changes: list[str]
    acceptance_criteria: str
    associated_tests: list[str]
    associated_spec: str
    review_status: str  # verified / unverified / ambiguous


RULES: dict[str, BusinessRule] = {
    "R001": BusinessRule(
        rule_id="R001",
        title="Inventory cannot become negative",
        requirement=(
            "WHEN an issue or transfer exceeds available stock, "
            "THE SYSTEM SHALL reject the operation without changing the inventory balance."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_issu / _cmd_inv_trnf",
        source_lines="L221-L251 (ISSU), L287-L302 (TRNF)",
        preconditions=["Item exists in registry", "Location valid", "Quantity positive"],
        expected_result="Operation rejected with 'INSUFFICIENT STOCK' error",
        failure_behaviour="State unchanged, rejection transaction recorded",
        state_changes=["Rejection transaction appended to log"],
        acceptance_criteria="Issue of 9999 from stock of 500 → rejected; stock remains 500",
        associated_tests=["test_r001_insufficient_stock", "test_r001_state_preserved"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R002": BusinessRule(
        rule_id="R002",
        title="Unknown inventory items are rejected",
        requirement=(
            "WHEN an operation references an item not in the registry, "
            "THE SYSTEM SHALL reject the operation with an 'ITEM NOT FOUND' error."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_recv / _cmd_inv_issu / _cmd_inv_trnf / _cmd_inv_adjt",
        source_lines="Item-existence checks at start of each operation method",
        preconditions=["Command well-formed"],
        expected_result="Operation rejected; no state change to items",
        failure_behaviour="Rejection transaction recorded with reason",
        state_changes=["Rejection transaction appended"],
        acceptance_criteria="INV RECV UNKNOWN1 10 A1 → rejected; item count unchanged",
        associated_tests=["test_r002_unknown_item"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R003": BusinessRule(
        rule_id="R003",
        title="Transfer quantities must not exceed available stock",
        requirement=(
            "WHEN a transfer quantity exceeds the item's available stock, "
            "THE SYSTEM SHALL reject the transfer."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_trnf",
        source_lines="R003 check block",
        preconditions=["Item exists", "Both locations valid", "Quantity positive"],
        expected_result="Transfer rejected with 'INSUFFICIENT STOCK' error",
        failure_behaviour="No location change, no state change",
        state_changes=["Rejection transaction appended"],
        acceptance_criteria="TRNF of 9999 from 500 stock → rejected",
        associated_tests=["test_r003_transfer_insufficient"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R004": BusinessRule(
        rule_id="R004",
        title="Invalid locations are rejected",
        requirement=(
            "WHEN an operation references a location outside A1-D8, "
            "THE SYSTEM SHALL reject the operation with an 'INVALID LOCATION' error."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_recv / _cmd_inv_issu / _cmd_inv_trnf",
        source_lines="Location validation blocks in each operation method",
        preconditions=["Item exists"],
        expected_result="Operation rejected",
        failure_behaviour="No state change",
        state_changes=["Rejection transaction appended"],
        acceptance_criteria="INV RECV BOLT-M12 10 Z9 → rejected",
        associated_tests=["test_r004_invalid_location"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R005": BusinessRule(
        rule_id="R005",
        title="Internal transfers conserve total inventory",
        requirement=(
            "WHEN an internal transfer completes, "
            "THE SYSTEM SHALL preserve the item's total quantity, changing only its location."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_trnf",
        source_lines="R005 conservation comment block",
        preconditions=["All transfer validations passed"],
        expected_result="Quantity unchanged, location updated to destination",
        failure_behaviour="Not applicable — transfer either fully succeeds or not at all",
        state_changes=["Item location updated", "Transfer transaction recorded"],
        acceptance_criteria="TRNF 100 from stock of 500 → quantity remains 500, location updated",
        associated_tests=["test_r005_transfer_conserves"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R006": BusinessRule(
        rule_id="R006",
        title="Duplicate transactions are independently recorded (no built-in idempotency)",
        requirement=(
            "WHEN the same operation is executed twice, "
            "THE SYSTEM SHALL record both transactions independently with unique IDs."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyState.next_tx_id",
        source_lines="Counter increment block",
        preconditions=["Valid operation"],
        expected_result="Each execution gets a unique sequential transaction ID",
        failure_behaviour="Not applicable",
        state_changes=["Each execution appends a new transaction"],
        acceptance_criteria="Two consecutive identical RECVs produce two distinct TX IDs",
        associated_tests=["test_r006_duplicate_transactions"],
        associated_spec="differential-verification",
        review_status="verified",
    ),
    "R007": BusinessRule(
        rule_id="R007",
        title="Rejected transactions preserve business state",
        requirement=(
            "WHEN an operation is rejected, "
            "THE SYSTEM SHALL leave all item quantities and locations unchanged."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._reject",
        source_lines="R007 rejection handler",
        preconditions=["Operation fails validation"],
        expected_result="Only a rejection transaction is recorded; items untouched",
        failure_behaviour="Not applicable — this is the rejection handler",
        state_changes=["Rejection transaction appended, nothing else"],
        acceptance_criteria="Rejected ISSU of 9999 → quantity remains 500",
        associated_tests=["test_r007_rejection_preserves_state"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R008": BusinessRule(
        rule_id="R008",
        title="Receiving inventory increases stock correctly",
        requirement=(
            "WHEN stock is received for a valid item at a valid location, "
            "THE SYSTEM SHALL increase the quantity by exactly the received amount."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_recv",
        source_lines="R008 increase block",
        preconditions=["Item exists", "Location valid", "Quantity positive"],
        expected_result="quantity += received_amount",
        failure_behaviour="Not applicable — validated before execution",
        state_changes=["Item quantity increased", "Location updated", "RECV transaction recorded"],
        acceptance_criteria="RECV 100 to 500 stock → 600",
        associated_tests=["test_r008_receive_increases"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R009": BusinessRule(
        rule_id="R009",
        title="Issuing inventory decreases stock correctly",
        requirement=(
            "WHEN stock is issued for a valid item, "
            "THE SYSTEM SHALL decrease the quantity by exactly the issued amount."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_inv_issu",
        source_lines="R009 decrease block",
        preconditions=["Item exists", "Location valid", "Quantity positive", "Sufficient stock"],
        expected_result="quantity -= issued_amount",
        failure_behaviour="Not applicable — validated before execution",
        state_changes=["Item quantity decreased", "ISSU transaction recorded"],
        acceptance_criteria="ISSU 50 from 500 → 450",
        associated_tests=["test_r009_issue_decreases"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R010": BusinessRule(
        rule_id="R010",
        title="Transaction identifiers follow the sequential counter contract",
        requirement=(
            "WHEN a transaction is recorded, "
            "THE SYSTEM SHALL assign a sequential ID in the form TX-YYYYMMDD-NNNN."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyState.next_tx_id",
        source_lines="Counter format block",
        preconditions=["Any recorded transaction"],
        expected_result="ID matches TX-YYYYMMDD-NNNN",
        failure_behaviour="Not applicable",
        state_changes=["Counter incremented"],
        acceptance_criteria="First transaction of the session → TX-<date>-0001",
        associated_tests=["test_r010_tx_id_format"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R011": BusinessRule(
        rule_id="R011",
        title="Invalid numeric quantities are rejected",
        requirement=(
            "WHEN a quantity is not a strictly positive integer (zero, negative, float, non-numeric), "
            "THE SYSTEM SHALL reject the operation."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._parse_positive_int",
        source_lines="Parser method",
        preconditions=["Item exists", "Location valid"],
        expected_result="Zero, negative, float, or non-numeric quantities are rejected",
        failure_behaviour="Rejection transaction recorded",
        state_changes=["Rejection transaction appended"],
        acceptance_criteria=(
            "INV RECV BOLT-M12 0 A1 → rejected; "
            "INV ISSU BOLT-M12 -5 A1 → rejected; "
            "INV RECV BOLT-M12 1.5 A1 → rejected; "
            "INV ISSU BOLT-M12 MANY A1 → rejected"
        ),
        associated_tests=["test_r011_invalid_quantity"],
        associated_spec="legacy-extraction",
        review_status="verified",
    ),
    "R012": BusinessRule(
        rule_id="R012",
        title="Reconciliation reports match transaction log",
        requirement=(
            "WHEN reconciliation runs, "
            "THE SYSTEM SHALL report counts consistent with the recorded transactions "
            "and flag negative or overstock balances."
        ),
        source_file="backend/app/legacy/engine.py",
        source_function="LegacyEngine._cmd_rcn_check",
        source_lines="Reconciliation block",
        preconditions=["Transactions recorded"],
        expected_result="Accepted+rejected counts match log; anomalies flagged",
        failure_behaviour="Not applicable (read-only operation)",
        state_changes=["No state change"],
        acceptance_criteria="After 1 RECV + 1 ISSU: total=2, accepted=2, rejected=0, status=clean",
        associated_tests=["test_r012_reconciliation"],
        associated_spec="differential-verification",
        review_status="verified",
    ),
}


def get_rule(rule_id: str) -> BusinessRule:
    return RULES[rule_id]


def get_all_rules() -> list[BusinessRule]:
    return list(RULES.values())


def get_rule_dict(rule_id: str) -> dict:
    r = RULES.get(rule_id)
    if not r:
        return {}
    return {
        "rule_id": r.rule_id,
        "title": r.title,
        "requirement": r.requirement,
        "source_file": r.source_file,
        "source_function": r.source_function,
        "source_lines": r.source_lines,
        "preconditions": r.preconditions,
        "expected_result": r.expected_result,
        "failure_behaviour": r.failure_behaviour,
        "state_changes": r.state_changes,
        "acceptance_criteria": r.acceptance_criteria,
        "associated_tests": r.associated_tests,
        "associated_spec": r.associated_spec,
        "review_status": r.review_status,
    }
