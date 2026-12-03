"""Mutation Laboratory — controlled defect injection for the modern engine.

Each mutation affects REAL execution. No fake failures.
Mutations are only allowed for the modern engine — the legacy baseline is immutable.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class MutationSpec:
    id: str
    name: str
    description: str
    affected_rule: str
    affected_method: str
    expected_behaviour: str
    mutated_behaviour: str
    business_consequence: str
    detected_by_scenarios: list[str]


MUTATIONS: dict[str, MutationSpec] = {
    "M001": MutationSpec(
        id="M001",
        name="Remove Insufficient-Stock Protection",
        description="Disables the R001 check that prevents issuing more stock than available.",
        affected_rule="R001",
        affected_method="ModernEngine.issue",
        expected_behaviour="Issue of quantity > available is rejected; stock remains unchanged.",
        mutated_behaviour="Issue of any quantity is accepted; stock can go negative.",
        business_consequence=(
            "The warehouse could record negative inventory, allowing items "
            "to be issued that do not physically exist."
        ),
        detected_by_scenarios=["S003", "S013"],
    ),
    "M002": MutationSpec(
        id="M002",
        name="Reverse Quantity Validation (Add Instead of Subtract)",
        description="Issue operation adds quantity to stock instead of subtracting it.",
        affected_rule="R009",
        affected_method="ModernEngine.issue",
        expected_behaviour="Issuing 50 units from a stock of 500 leaves 450.",
        mutated_behaviour="Issuing 50 units from a stock of 500 leaves 550.",
        business_consequence=(
            "Inventory grows every time goods are shipped, completely "
            "invalidating the stock count."
        ),
        detected_by_scenarios=["S002", "S018", "S023"],
    ),
    "M003": MutationSpec(
        id="M003",
        name="Off-By-One Inventory Decrement",
        description="Issue subtracts (qty - 1) instead of qty — one unit is never deducted.",
        affected_rule="R009",
        affected_method="ModernEngine.issue",
        expected_behaviour="Issuing 50 units from 500 leaves exactly 450.",
        mutated_behaviour="Issuing 50 units from 500 leaves 451.",
        business_consequence=(
            "One phantom unit accrues per issue transaction. Over thousands "
            "of transactions, the inventory overcount becomes operationally significant."
        ),
        detected_by_scenarios=["S002", "S018"],
    ),
    "M004": MutationSpec(
        id="M004",
        name="Location Never Updated On Transfer",
        description="Transfer records the transaction but never updates the item's location — the source bay is never released.",
        affected_rule="R005",
        affected_method="ModernEngine.transfer",
        expected_behaviour="After a transfer the item's location is the destination; quantity is conserved.",
        mutated_behaviour="The item's location remains at the source; the destination is credited on paper only.",
        business_consequence=(
            "Warehouse staff physically move the goods but the system still "
            "records them at the old bay. Goods become unlocatable, and "
            "pick-path optimisation sends workers to empty racks."
        ),
        detected_by_scenarios=["S014"],
    ),
    "M005": MutationSpec(
        id="M005",
        name="Modify State After Rejected Transaction",
        description="A rejected ISSU decrements quantity by 1 even though the operation failed.",
        affected_rule="R007",
        affected_method="ModernEngine._reject",
        expected_behaviour="Rejected operations leave business state completely unchanged.",
        mutated_behaviour="A rejected issue silently removes 1 unit from stock.",
        business_consequence=(
            "Every rejection silently corrupts inventory. High-rejection environments "
            "(common at period-end) will show progressive phantom shrinkage."
        ),
        detected_by_scenarios=["S003", "S013", "S017"],
    ),
    "M006": MutationSpec(
        id="M006",
        name="Disable Duplicate Transaction Protection",
        description="Consecutive duplicate operations are not independently recorded.",
        affected_rule="R006",
        affected_method="ModernEngine._record_tx",
        expected_behaviour="Each transaction is independently recorded with a unique ID.",
        mutated_behaviour="Consecutive duplicate operations reuse the last transaction.",
        business_consequence=(
            "Duplicate shipments or receipts may not be audited, making "
            "discrepancy detection impossible."
        ),
        detected_by_scenarios=["S026"],
    ),
    "M007": MutationSpec(
        id="M007",
        name="Exclude Transaction From Reconciliation",
        description="The last accepted transaction is omitted from the reconciliation count.",
        affected_rule="R012",
        affected_method="ModernEngine.reconcile",
        expected_behaviour="Reconciliation reports all accepted transactions accurately.",
        mutated_behaviour="Reconciliation under-counts accepted transactions by 1.",
        business_consequence=(
            "Audits would show a discrepancy between transaction logs and "
            "reconciliation totals, undermining trust in the audit trail."
        ),
        detected_by_scenarios=["S019"],
    ),
}


class MutationLab:
    """Manages controlled mutation activation and verification."""

    # Allowed mutation IDs — prevents arbitrary code injection
    ALLOWED_MUTATIONS = set(MUTATIONS.keys())

    # Active state lives in the modern engine's session-scoped mutation set,
    # so the lab is stateless and safe to share across visitor sessions.

    def activate(self, mutation_id: str) -> bool:
        """Activate a mutation. Returns False if ID is not in allowlist."""
        if mutation_id not in self.ALLOWED_MUTATIONS:
            return False
        from ..modern.engine import activate_mutation
        activate_mutation(mutation_id)
        return True

    def deactivate(self, mutation_id: str) -> bool:
        if mutation_id not in self.ALLOWED_MUTATIONS:
            return False
        from ..modern.engine import deactivate_mutation
        deactivate_mutation(mutation_id)
        return True

    def clear_all(self):
        from ..modern.engine import clear_mutations
        clear_mutations()

    def get_active(self) -> list[str]:
        from ..modern.engine import get_active_mutations
        return sorted(get_active_mutations())

    def get_spec(self, mutation_id: str) -> Optional[MutationSpec]:
        return MUTATIONS.get(mutation_id)

    def list_all(self) -> list[MutationSpec]:
        return list(MUTATIONS.values())
