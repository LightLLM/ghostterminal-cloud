"""Modern Inventory Engine — independent implementation.

Implements the same business rules as the PHANTOM-9000 legacy engine
using a fully typed, structured Python API.

This module must NOT import from app.legacy.
Business logic is implemented independently to allow meaningful
differential verification.
"""
import copy
import hashlib
import json
from contextvars import ContextVar
from datetime import datetime
from typing import Optional

from .models import (
    AdjustRequest,
    InventoryItem,
    IssueRequest,
    OperationResult,
    OperationType,
    ReceiveRequest,
    ReconciliationResult,
    Transaction,
    TransactionStatus,
    TransferRequest,
)

# Valid warehouse locations (same contract as legacy)
VALID_LOCATIONS = {
    f"{col}{bay}"
    for col in "ABCD"
    for bay in range(1, 9)
}

# Active mutations (populated by MutationLab).
#
# The set is scoped per visitor session: the API binds the caller's own
# set via `use_mutation_scope()` so that one visitor activating M001 on a
# shared public deployment never affects another visitor's verification.
# When no scope is bound (CLI, unit tests, requests without a session id)
# the process-wide default set is used, preserving the original behaviour.
_default_mutations: set[str] = set()
_mutation_scope: ContextVar[Optional[set[str]]] = ContextVar("mutation_scope", default=None)


class _ActiveMutations:
    """Set-like proxy to the mutation set of the current session."""

    @staticmethod
    def _current() -> set[str]:
        scoped = _mutation_scope.get()
        return _default_mutations if scoped is None else scoped

    def __contains__(self, mutation_id: object) -> bool:
        return mutation_id in self._current()

    def __iter__(self):
        return iter(set(self._current()))

    def __len__(self) -> int:
        return len(self._current())

    def add(self, mutation_id: str) -> None:
        self._current().add(mutation_id)

    def discard(self, mutation_id: str) -> None:
        self._current().discard(mutation_id)

    def clear(self) -> None:
        self._current().clear()


_active_mutations = _ActiveMutations()


def use_mutation_scope(scope: set[str]) -> None:
    """Bind `scope` as the active-mutation set for the current request context."""
    _mutation_scope.set(scope)


def default_mutation_scope() -> set[str]:
    return _default_mutations


def activate_mutation(mutation_id: str):
    _active_mutations.add(mutation_id)


def deactivate_mutation(mutation_id: str):
    _active_mutations.discard(mutation_id)


def clear_mutations():
    _active_mutations.clear()


def get_active_mutations() -> set[str]:
    return set(_active_mutations)


class ModernEngine:
    """Modern inventory engine with typed requests and structured responses.

    State is fully independent from the legacy engine.
    Each instance holds its own items and transaction log.
    """

    def __init__(self):
        self.items: dict[str, InventoryItem] = {}
        self.transactions: list[Transaction] = []
        self._tx_counter: int = 0
        self._operator: str = "SYS001"

    # ------------------------------------------------------------------ #
    #  Fixture loading                                                     #
    # ------------------------------------------------------------------ #

    def load_fixture(self, items: list[dict]):
        """Load items from a fixture dataset. Clears existing state."""
        self.items = {}
        self.transactions = []
        self._tx_counter = 0
        for rec in items:
            item = InventoryItem(
                item_id=rec["item_id"].upper().strip(),
                description=rec.get("description", ""),
                unit=rec.get("unit", "EACH").upper(),
                location=rec.get("location", "A1").upper(),
                quantity=int(rec["quantity"]),
                reorder_point=int(rec.get("reorder_point", 0)),
                max_quantity=int(rec.get("max_quantity", 9999)),
            )
            self.items[item.item_id] = item

    # ------------------------------------------------------------------ #
    #  Inventory operations                                                #
    # ------------------------------------------------------------------ #

    def receive(self, req: ReceiveRequest) -> OperationResult:
        """R008, R002, R004, R011: Receive stock into inventory."""
        item_id = req.item_id.upper()

        # R002: Item must exist
        item = self.items.get(item_id)
        if item is None:
            return self._reject(item_id, req.quantity, OperationType.RECV,
                                "ITEM NOT FOUND IN REGISTRY")

        # R004: Location must be valid
        if req.location.upper() not in VALID_LOCATIONS:
            return self._reject(item_id, req.quantity, OperationType.RECV,
                                f"INVALID LOCATION '{req.location}'")

        # R008: Increase stock
        qty_before = item.quantity
        item.quantity += req.quantity
        item.location = req.location.upper()
        tx = self._record_tx(OperationType.RECV, item_id, req.quantity,
                             None, req.location, TransactionStatus.OK)
        return OperationResult(
            success=True,
            tx_id=tx.tx_id,
            message=f"RECV accepted: +{req.quantity} {item.unit}",
            item_id=item_id,
            quantity_before=qty_before,
            quantity_after=item.quantity,
        )

    def issue(self, req: IssueRequest) -> OperationResult:
        """R001, R009, R002, R004, R011: Issue stock from inventory.

        Mutations that may affect this method:
          M001 — removes insufficient-stock protection
          M002 — reverses quantity validation
          M003 — off-by-one decrement
        """
        item_id = req.item_id.upper()

        # R002: Item must exist
        item = self.items.get(item_id)
        if item is None:
            return self._reject(item_id, req.quantity, OperationType.ISSU,
                                "ITEM NOT FOUND IN REGISTRY")

        # R004: Location must be valid
        if req.location.upper() not in VALID_LOCATIONS:
            return self._reject(item_id, req.quantity, OperationType.ISSU,
                                f"INVALID LOCATION '{req.location}'")

        # R001: Insufficient stock check
        # M001: Remove insufficient-stock protection
        if "M001" not in _active_mutations:
            if req.quantity > item.quantity:
                return self._reject(
                    item_id, req.quantity, OperationType.ISSU,
                    f"INSUFFICIENT STOCK: REQUESTED {req.quantity}, AVAILABLE {item.quantity}"
                )

        # M002: Reverse quantity validation (bug: adds instead of subtracts)
        qty_before = item.quantity
        if "M002" in _active_mutations:
            item.quantity += req.quantity   # BUG: adds instead of subtracts
        elif "M003" in _active_mutations:
            item.quantity -= (req.quantity - 1)  # BUG: off-by-one
        else:
            # R009: Correct decrement
            item.quantity -= req.quantity

        tx = self._record_tx(OperationType.ISSU, item_id, req.quantity,
                             req.location, None, TransactionStatus.OK)
        return OperationResult(
            success=True,
            tx_id=tx.tx_id,
            message=f"ISSU accepted: -{req.quantity} {item.unit}",
            item_id=item_id,
            quantity_before=qty_before,
            quantity_after=item.quantity,
        )

    def transfer(self, req: TransferRequest) -> OperationResult:
        """R005, R003, R004, R011: Transfer stock between locations.

        Mutations:
          M004 — credit destination without debiting source
        """
        item_id = req.item_id.upper()

        # R002: Item must exist
        item = self.items.get(item_id)
        if item is None:
            return self._reject(item_id, req.quantity, OperationType.TRNF,
                                "ITEM NOT FOUND IN REGISTRY")

        # R004: Both locations valid
        if req.location_from.upper() not in VALID_LOCATIONS:
            return self._reject(item_id, req.quantity, OperationType.TRNF,
                                f"INVALID SOURCE LOCATION '{req.location_from}'")
        if req.location_to.upper() not in VALID_LOCATIONS:
            return self._reject(item_id, req.quantity, OperationType.TRNF,
                                f"INVALID DESTINATION LOCATION '{req.location_to}'")

        # R003: Quantity not exceeding available
        if req.quantity > item.quantity:
            return self._reject(
                item_id, req.quantity, OperationType.TRNF,
                f"INSUFFICIENT STOCK: REQUESTED {req.quantity}, AVAILABLE {item.quantity}"
            )

        # R005: Conserve total inventory
        qty_before = item.quantity
        # M004: Credit destination without debiting source.
        # Correct behaviour: the item's location moves to the destination
        # (source bay is released). M004: location tracking is broken —
        # the item is credited at the destination but never released from
        # the source, so the location field is left stale.
        if "M004" not in _active_mutations:
            item.location = req.location_to.upper()
        # else: BUG — location stays at source; destination credited, source never released

        tx = self._record_tx(OperationType.TRNF, item_id, req.quantity,
                             req.location_from, req.location_to, TransactionStatus.OK)
        return OperationResult(
            success=True,
            tx_id=tx.tx_id,
            message=f"TRNF accepted: {req.quantity} {item.unit} {req.location_from}→{req.location_to}",
            item_id=item_id,
            quantity_before=qty_before,
            quantity_after=item.quantity,
        )

    def adjust(self, req: AdjustRequest) -> OperationResult:
        """Absolute inventory adjustment."""
        item_id = req.item_id.upper()

        item = self.items.get(item_id)
        if item is None:
            return self._reject(item_id, req.new_quantity, OperationType.ADJT,
                                "ITEM NOT FOUND IN REGISTRY")

        # M005: Modify state after a rejected transaction
        # This mutation is tested in reconciliation — see mutation_lab
        qty_before = item.quantity
        item.quantity = req.new_quantity
        delta = req.new_quantity - qty_before
        tx = self._record_tx(OperationType.ADJT, item_id, delta,
                             item.location, item.location, TransactionStatus.OK)
        return OperationResult(
            success=True,
            tx_id=tx.tx_id,
            message=f"ADJT accepted: {qty_before} → {req.new_quantity}",
            item_id=item_id,
            quantity_before=qty_before,
            quantity_after=item.quantity,
        )

    def record_validation_rejection(
        self, operation: OperationType, item_id: str, reason: str
    ) -> None:
        """Record a rejection caused by request validation failure (R011).

        The legacy engine records a rejection transaction for invalid
        quantities; the modern engine must do the same so transaction
        record counts remain comparable.
        """
        self._record_tx(operation, item_id.upper(), 0, None, None,
                        TransactionStatus.REJECT, reason[:30])

    # ------------------------------------------------------------------ #
    #  Query operations                                                    #
    # ------------------------------------------------------------------ #

    def list_items(self, location: Optional[str] = None) -> list[InventoryItem]:
        """List all items, optionally filtered by location."""
        items = list(self.items.values())
        if location:
            items = [i for i in items if i.location == location.upper()]
        return sorted(items, key=lambda x: x.item_id)

    def get_item(self, item_id: str) -> Optional[InventoryItem]:
        return self.items.get(item_id.upper())

    def get_transactions(self, limit: int = 20) -> list[Transaction]:
        return self.transactions[-limit:]

    def get_transaction(self, tx_id: str) -> Optional[Transaction]:
        for t in self.transactions:
            if t.tx_id == tx_id:
                return t
        return None

    def reconcile(self) -> ReconciliationResult:
        """R012: Verify transaction history matches current state."""
        ok_count = sum(1 for t in self.transactions if t.status == TransactionStatus.OK)
        rjct_count = sum(1 for t in self.transactions if t.status == TransactionStatus.REJECT)
        total = len(self.transactions)

        anomalies = []
        for item in sorted(self.items.values(), key=lambda x: x.item_id):
            if item.quantity < 0:
                anomalies.append(f"NEGATIVE STOCK: {item.item_id} qty={item.quantity}")
            if item.quantity > item.max_quantity:
                anomalies.append(f"OVERSTOCK: {item.item_id} qty={item.quantity} max={item.max_quantity}")

        # M007: Exclude a legitimate transaction from reconciliation
        if "M007" in _active_mutations and self.transactions:
            # Pretend the last accepted transaction didn't happen
            last_ok = next((t for t in reversed(self.transactions)
                            if t.status == TransactionStatus.OK), None)
            if last_ok:
                ok_count_reported = ok_count - 1  # miscount
                anomalies.append(f"[M007-BUG] Transaction {last_ok.tx_id} omitted from reconciliation")
            else:
                ok_count_reported = ok_count
        else:
            ok_count_reported = ok_count

        status = "CLEAN" if not anomalies else "ANOMALIES DETECTED"
        return ReconciliationResult(
            total_transactions=total,
            accepted=ok_count_reported,
            rejected=rjct_count,
            anomalies=anomalies,
            status=status,
        )

    def snapshot_fingerprint(self) -> str:
        """Return SHA-256 of canonical state serialization."""
        canonical = json.dumps(
            {
                "items": {
                    k: {
                        "item_id": v.item_id,
                        "quantity": v.quantity,
                        "location": v.location,
                    }
                    for k, v in sorted(self.items.items())
                },
                "tx_count": len(self.transactions),
                "tx_ids": [t.tx_id for t in self.transactions],
            },
            sort_keys=True,
        )
        return hashlib.sha256(canonical.encode()).hexdigest()

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _reject(
        self, item_id: str, quantity: int, operation: OperationType, reason: str
    ) -> OperationResult:
        """Record rejection without modifying inventory state (R007).

        M005: Mutation that modifies state after rejection.
        """
        # M005: incorrectly modify state on rejection
        if "M005" in _active_mutations:
            item = self.items.get(item_id)
            if item is not None and operation == OperationType.ISSU:
                item.quantity -= 1  # BUG: modifies state on rejection

        self._record_tx(operation, item_id, quantity, None, None,
                        TransactionStatus.REJECT, reason)
        return OperationResult(
            success=False,
            message=f"REJECTED: {reason}",
            item_id=item_id,
            reject_reason=reason,
        )

    def _record_tx(
        self,
        operation: OperationType,
        item_id: str,
        quantity: int,
        loc_from: Optional[str],
        loc_to: Optional[str],
        status: TransactionStatus,
        reason: Optional[str] = None,
    ) -> Transaction:
        self._tx_counter += 1
        date = datetime.utcnow().strftime("%Y%m%d")
        tx_id = f"TX-{date}-{self._tx_counter:04d}"

        # M006: Disable duplicate transaction protection (omit from log)
        if "M006" in _active_mutations and len(self.transactions) > 0:
            last = self.transactions[-1]
            if (last.operation == operation and last.item_id == item_id
                    and last.quantity == quantity):
                # BUG: allow duplicate without recording
                return last

        tx = Transaction(
            tx_id=tx_id,
            timestamp=datetime.utcnow(),
            operation=operation,
            item_id=item_id,
            quantity=quantity,
            location_from=loc_from,
            location_to=loc_to,
            operator=self._operator,
            status=status,
            reject_reason=reason,
        )
        self.transactions.append(tx)
        return tx
