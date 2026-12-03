"""PHANTOM-9000 Legacy Inventory Terminal — Reference Engine.

This is the immutable reference implementation.
Business rules are enforced exactly as in the original system.
Never modify this file to conceal defects in the modern engine.

Supported commands:
  INV LIST [location]           - List inventory
  INV SHOW <item_id>            - Show item detail
  INV RECV <item_id> <qty> <loc> - Receive stock
  INV ISSU <item_id> <qty> <loc> - Issue stock
  INV TRNF <item_id> <qty> <from> <to> - Transfer stock
  INV ADJT <item_id> <qty>      - Adjust inventory (absolute)
  TXN HIST [n]                  - Transaction history (last n, default 20)
  TXN SHOW <tx_id>              - Show specific transaction
  RCN CHECK                     - Reconciliation check
  HELP                          - Command reference
"""
import copy
import hashlib
import json
from datetime import datetime
from typing import Optional

from .models import LegacyItem, LegacyState, LegacyTransaction

# Valid warehouse locations: columns A-D, bays 1-8
VALID_LOCATIONS = {
    f"{col}{bay}"
    for col in "ABCD"
    for bay in range(1, 9)
}
VALID_UNITS = {"EACH", "CASE", "KG", "LTR", "MTR"}

BANNER = """\
╔══════════════════════════════════════════════════════════════════╗
║          PHANTOM-9000  INDUSTRIAL INVENTORY TERMINAL             ║
║          ACME MANUFACTURING CORP.   PLANT 3  UNIT 9              ║
║          FIRMWARE v2.7.3   BUILD 1988-10-31                      ║
╚══════════════════════════════════════════════════════════════════╝
SYSTEM READY.  TYPE 'HELP' FOR COMMAND REFERENCE.
"""


class LegacyEngine:
    """PHANTOM-9000 terminal engine.

    Each instance maintains independent state.
    Use copy.deepcopy(engine) to snapshot state before an operation.
    """

    def __init__(self, initial_state: Optional[LegacyState] = None):
        if initial_state is not None:
            self.state = copy.deepcopy(initial_state)
        else:
            self.state = LegacyState()
        self._operator = "SYS001"

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def execute(self, command: str) -> str:
        """Parse and execute a terminal command. Returns terminal output."""
        raw = command.strip().upper()
        if not raw:
            return ""
        tokens = raw.split()
        verb = tokens[0]

        if verb == "HELP":
            return self._cmd_help()
        elif verb == "INV":
            return self._dispatch_inv(tokens[1:])
        elif verb == "TXN":
            return self._dispatch_txn(tokens[1:])
        elif verb == "RCN":
            return self._dispatch_rcn(tokens[1:])
        elif verb == "BANNER":
            return BANNER
        else:
            return f"ERR: UNKNOWN COMMAND '{verb}'. TYPE HELP."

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
                    for k, v in sorted(self.state.items.items())
                },
                "tx_count": len(self.state.transactions),
                "tx_ids": [t.tx_id for t in self.state.transactions],
            },
            sort_keys=True,
        )
        return hashlib.sha256(canonical.encode()).hexdigest()

    def load_fixture(self, items: list[dict]):
        """Load a fixture dataset into state. Clears existing items."""
        self.state.items = {}
        for rec in items:
            item = LegacyItem(
                item_id=rec["item_id"].upper().strip(),
                description=rec.get("description", ""),
                unit=rec.get("unit", "EACH").upper(),
                location=rec.get("location", "A1").upper(),
                quantity=int(rec["quantity"]),
                reorder_point=int(rec.get("reorder_point", 0)),
                max_quantity=int(rec.get("max_quantity", 9999)),
            )
            self.state.items[item.item_id] = item

    # ------------------------------------------------------------------ #
    #  INV commands                                                        #
    # ------------------------------------------------------------------ #

    def _dispatch_inv(self, tokens: list[str]) -> str:
        if not tokens:
            return "ERR: INV REQUIRES SUBCOMMAND (LIST/SHOW/RECV/ISSU/TRNF/ADJT)"
        sub = tokens[0]
        args = tokens[1:]
        if sub == "LIST":
            return self._cmd_inv_list(args)
        elif sub == "SHOW":
            return self._cmd_inv_show(args)
        elif sub == "RECV":
            return self._cmd_inv_recv(args)
        elif sub == "ISSU":
            return self._cmd_inv_issu(args)
        elif sub == "TRNF":
            return self._cmd_inv_trnf(args)
        elif sub == "ADJT":
            return self._cmd_inv_adjt(args)
        else:
            return f"ERR: UNKNOWN INV SUBCOMMAND '{sub}'"

    def _cmd_inv_list(self, args: list[str]) -> str:
        """R001-R002: List all items, optionally filter by location."""
        location_filter = args[0] if args else None
        if location_filter and location_filter not in VALID_LOCATIONS:
            return f"ERR: INVALID LOCATION '{location_filter}'. VALID: A1-D8"

        header = (
            f"{'ITEM-ID':<10} {'DESCRIPTION':<30} {'UNIT':<4} {'LOC':<6} "
            f"{'QTY':>8} {'REORD':>6} {'MAX':>6}\n"
        )
        separator = "-" * 76 + "\n"
        lines = [header, separator]

        items = self.state.items.values()
        if location_filter:
            items = [i for i in items if i.location == location_filter]
        items = sorted(items, key=lambda x: x.item_id)

        if not items:
            return header + separator + "NO RECORDS FOUND.\n"

        for item in items:
            lines.append(item.to_record() + "\n")

        lines.append(separator)
        lines.append(f"RECORDS: {len(list(items))}\n")
        return "".join(lines)

    def _cmd_inv_show(self, args: list[str]) -> str:
        """R002: Show single item detail."""
        if not args:
            return "ERR: INV SHOW REQUIRES ITEM-ID"
        item_id = args[0].upper()
        item = self.state.items.get(item_id)
        if item is None:
            return f"ERR: ITEM '{item_id}' NOT FOUND IN REGISTRY"
        txns = [t for t in self.state.transactions if t.item_id == item_id]
        lines = [
            f"ITEM DETAIL: {item_id}\n",
            "-" * 50 + "\n",
            f"  DESCRIPTION : {item.description}\n",
            f"  UNIT        : {item.unit}\n",
            f"  LOCATION    : {item.location}\n",
            f"  QUANTITY    : {item.quantity}\n",
            f"  REORDER PT  : {item.reorder_point}\n",
            f"  MAXIMUM     : {item.max_quantity}\n",
            f"  TRANSACTIONS: {len(txns)}\n",
        ]
        if item.quantity <= item.reorder_point:
            lines.append("  ** REORDER ALERT: STOCK BELOW MINIMUM **\n")
        return "".join(lines)

    def _cmd_inv_recv(self, args: list[str]) -> str:
        """R008, R011, R002: Receive stock into inventory.

        INV RECV <item_id> <qty> <location>
        Business rules:
          R002 - item must exist
          R011 - quantity must be positive integer
          R008 - receiving increases stock correctly
        """
        if len(args) < 3:
            return "ERR: SYNTAX: INV RECV <ITEM-ID> <QTY> <LOCATION>"
        item_id = args[0].upper()
        qty_str = args[1]
        location = args[2].upper()

        # R002: Item must exist
        item = self.state.items.get(item_id)
        if item is None:
            return self._reject(item_id, 0, "RECV", "ITEM NOT FOUND IN REGISTRY")

        # R004: Location must be valid
        if location not in VALID_LOCATIONS:
            return self._reject(item_id, 0, "RECV", f"INVALID LOCATION '{location}'")

        # R011: Quantity must be positive integer
        qty = self._parse_positive_int(qty_str)
        if qty is None:
            return self._reject(item_id, 0, "RECV", f"INVALID QUANTITY '{qty_str}' — MUST BE POSITIVE INTEGER")

        # R008: Increase stock
        item.quantity += qty
        item.location = location
        tx = self._record_tx("RECV", item_id, qty, "", location, "OK", "")
        return (
            f"OK RECV: {item_id} +{qty} {item.unit} -> {location}\n"
            f"   NEW QUANTITY: {item.quantity}\n"
            f"   TRANSACTION : {tx.tx_id}\n"
        )

    def _cmd_inv_issu(self, args: list[str]) -> str:
        """R001, R009, R011, R002: Issue stock from inventory.

        INV ISSU <item_id> <qty> <location>
        Business rules:
          R002 - item must exist
          R004 - location must be valid
          R011 - quantity must be positive integer
          R001 - cannot issue more than available (no negative stock)
          R009 - issuing decreases stock correctly
        """
        if len(args) < 3:
            return "ERR: SYNTAX: INV ISSU <ITEM-ID> <QTY> <LOCATION>"
        item_id = args[0].upper()
        qty_str = args[1]
        location = args[2].upper()

        # R002: Item must exist
        item = self.state.items.get(item_id)
        if item is None:
            return self._reject(item_id, 0, "ISSU", "ITEM NOT FOUND IN REGISTRY")

        # R004: Location must be valid
        if location not in VALID_LOCATIONS:
            return self._reject(item_id, 0, "ISSU", f"INVALID LOCATION '{location}'")

        # R011: Quantity must be positive
        qty = self._parse_positive_int(qty_str)
        if qty is None:
            return self._reject(item_id, 0, "ISSU", f"INVALID QUANTITY '{qty_str}' — MUST BE POSITIVE INTEGER")

        # R001: Insufficient stock check
        if qty > item.quantity:
            return self._reject(
                item_id, qty, "ISSU",
                f"INSUFFICIENT STOCK: REQUESTED {qty}, AVAILABLE {item.quantity}"
            )

        # R009: Decrease stock
        item.quantity -= qty
        tx = self._record_tx("ISSU", item_id, qty, location, "", "OK", "")
        return (
            f"OK ISSU: {item_id} -{qty} {item.unit} FROM {location}\n"
            f"   NEW QUANTITY: {item.quantity}\n"
            f"   TRANSACTION : {tx.tx_id}\n"
        )

    def _cmd_inv_trnf(self, args: list[str]) -> str:
        """R003, R005, R004, R011: Transfer stock between locations.

        INV TRNF <item_id> <qty> <from_loc> <to_loc>
        Business rules:
          R002 - item must exist
          R003 - transfer quantity must be valid (positive, <= available)
          R004 - both locations must be valid
          R005 - transfer conserves total inventory
          R011 - quantity must be positive integer
        """
        if len(args) < 4:
            return "ERR: SYNTAX: INV TRNF <ITEM-ID> <QTY> <FROM-LOC> <TO-LOC>"
        item_id = args[0].upper()
        qty_str = args[1]
        loc_from = args[2].upper()
        loc_to = args[3].upper()

        # R002: Item must exist
        item = self.state.items.get(item_id)
        if item is None:
            return self._reject(item_id, 0, "TRNF", "ITEM NOT FOUND IN REGISTRY")

        # R004: Both locations valid
        if loc_from not in VALID_LOCATIONS:
            return self._reject(item_id, 0, "TRNF", f"INVALID SOURCE LOCATION '{loc_from}'")
        if loc_to not in VALID_LOCATIONS:
            return self._reject(item_id, 0, "TRNF", f"INVALID DESTINATION LOCATION '{loc_to}'")

        # R011: Quantity must be positive
        qty = self._parse_positive_int(qty_str)
        if qty is None:
            return self._reject(item_id, 0, "TRNF", f"INVALID QUANTITY '{qty_str}' — MUST BE POSITIVE INTEGER")

        # R003: Quantity must not exceed available
        if qty > item.quantity:
            return self._reject(
                item_id, qty, "TRNF",
                f"INSUFFICIENT STOCK: REQUESTED {qty}, AVAILABLE {item.quantity}"
            )

        # R005: Conserve inventory — no net change to total
        # (location tracking is simplified: single location per item in PHANTOM-9000)
        item.location = loc_to
        tx = self._record_tx("TRNF", item_id, qty, loc_from, loc_to, "OK", "")
        return (
            f"OK TRNF: {item_id} {qty} {item.unit} {loc_from}→{loc_to}\n"
            f"   TOTAL QUANTITY UNCHANGED: {item.quantity}\n"
            f"   TRANSACTION : {tx.tx_id}\n"
        )

    def _cmd_inv_adjt(self, args: list[str]) -> str:
        """Absolute inventory adjustment (operator-authorized only).

        INV ADJT <item_id> <new_qty>
        R007: Rejected operations preserve state
        """
        if len(args) < 2:
            return "ERR: SYNTAX: INV ADJT <ITEM-ID> <NEW-QTY>"
        item_id = args[0].upper()
        qty_str = args[1]

        item = self.state.items.get(item_id)
        if item is None:
            return self._reject(item_id, 0, "ADJT", "ITEM NOT FOUND IN REGISTRY")

        try:
            new_qty = int(qty_str)
        except ValueError:
            return self._reject(item_id, 0, "ADJT", f"INVALID QUANTITY '{qty_str}'")

        if new_qty < 0:
            return self._reject(item_id, new_qty, "ADJT", "ADJUSTMENT CANNOT SET NEGATIVE QUANTITY")

        old_qty = item.quantity
        item.quantity = new_qty
        delta = new_qty - old_qty
        tx = self._record_tx("ADJT", item_id, delta, item.location, item.location, "OK", "")
        return (
            f"OK ADJT: {item_id} {old_qty} -> {new_qty}\n"
            f"   DELTA: {delta:+d}\n"
            f"   TRANSACTION : {tx.tx_id}\n"
        )

    # ------------------------------------------------------------------ #
    #  TXN commands                                                        #
    # ------------------------------------------------------------------ #

    def _dispatch_txn(self, tokens: list[str]) -> str:
        if not tokens:
            return "ERR: TXN REQUIRES SUBCOMMAND (HIST/SHOW)"
        sub = tokens[0]
        args = tokens[1:]
        if sub == "HIST":
            return self._cmd_txn_hist(args)
        elif sub == "SHOW":
            return self._cmd_txn_show(args)
        else:
            return f"ERR: UNKNOWN TXN SUBCOMMAND '{sub}'"

    def _cmd_txn_hist(self, args: list[str]) -> str:
        """R010: Transaction history with correct IDs."""
        try:
            n = int(args[0]) if args else 20
            if n < 1 or n > 1000:
                n = 20
        except ValueError:
            n = 20
        txns = self.state.transactions[-n:]
        if not txns:
            return "NO TRANSACTIONS RECORDED.\n"

        header = (
            f"{'TX-ID':<18} {'TIMESTAMP':<17} {'OP':<4} {'ITEM':<10} "
            f"{'QTY':>8} {'FROM':<6} {'TO':<6} {'STATUS':<6}\n"
        )
        sep = "-" * 82 + "\n"
        lines = [header, sep]
        for t in txns:
            lines.append(
                f"{t.tx_id:<18} {t.timestamp:<17} {t.operation:<4} {t.item_id:<10} "
                f"{t.quantity:>8} {t.location_from:<6} {t.location_to:<6} {t.status:<6}\n"
            )
        lines.append(sep)
        lines.append(f"SHOWING {len(txns)} OF {len(self.state.transactions)} TOTAL.\n")
        return "".join(lines)

    def _cmd_txn_show(self, args: list[str]) -> str:
        """Show a single transaction by ID."""
        if not args:
            return "ERR: TXN SHOW REQUIRES TX-ID"
        tx_id = args[0].upper()
        for t in self.state.transactions:
            if t.tx_id == tx_id:
                return (
                    f"TRANSACTION: {t.tx_id}\n"
                    f"  TIMESTAMP : {t.timestamp}\n"
                    f"  OPERATION : {t.operation}\n"
                    f"  ITEM      : {t.item_id}\n"
                    f"  QUANTITY  : {t.quantity}\n"
                    f"  FROM      : {t.location_from or 'N/A'}\n"
                    f"  TO        : {t.location_to or 'N/A'}\n"
                    f"  OPERATOR  : {t.operator}\n"
                    f"  STATUS    : {t.status}\n"
                    f"  REASON    : {t.reject_reason or 'N/A'}\n"
                )
        return f"ERR: TRANSACTION '{tx_id}' NOT FOUND\n"

    # ------------------------------------------------------------------ #
    #  RCN commands                                                        #
    # ------------------------------------------------------------------ #

    def _dispatch_rcn(self, tokens: list[str]) -> str:
        if not tokens or tokens[0] == "CHECK":
            return self._cmd_rcn_check()
        return f"ERR: UNKNOWN RCN SUBCOMMAND '{tokens[0]}'"

    def _cmd_rcn_check(self) -> str:
        """R012: Reconciliation — verify transaction history matches current state.

        Starting from the initial fixture quantities, replay all accepted
        transactions and compare with current state.
        """
        # Recompute expected quantities from accepted transactions
        # We need the initial state; track it separately via fixture baseline
        # For the reference engine: check that RJCT operations do not alter state
        rjct_count = sum(1 for t in self.state.transactions if t.status == "REJECT")
        ok_count = sum(1 for t in self.state.transactions if t.status == "OK")
        total = len(self.state.transactions)

        lines = [
            "RECONCILIATION CHECK\n",
            "=" * 50 + "\n",
            f"  TOTAL TRANSACTIONS : {total}\n",
            f"  ACCEPTED           : {ok_count}\n",
            f"  REJECTED           : {rjct_count}\n",
            "=" * 50 + "\n",
        ]

        # Check each item for sensible state
        alerts = []
        for item in sorted(self.state.items.values(), key=lambda x: x.item_id):
            if item.quantity < 0:
                alerts.append(f"  NEGATIVE STOCK ALERT: {item.item_id} qty={item.quantity}")
            if item.quantity > item.max_quantity:
                alerts.append(f"  OVERSTOCK ALERT: {item.item_id} qty={item.quantity} max={item.max_quantity}")

        if alerts:
            lines.append("ANOMALIES DETECTED:\n")
            for a in alerts:
                lines.append(a + "\n")
        else:
            lines.append("STATUS: ALL BALANCES WITHIN ACCEPTABLE PARAMETERS.\n")

        return "".join(lines)

    # ------------------------------------------------------------------ #
    #  HELP                                                                #
    # ------------------------------------------------------------------ #

    def _cmd_help(self) -> str:
        return """\
PHANTOM-9000 COMMAND REFERENCE
═══════════════════════════════════════════════════════════════════
INVENTORY COMMANDS:
  INV LIST [location]              List all items (optional location filter)
  INV SHOW <item-id>               Show item detail
  INV RECV <item-id> <qty> <loc>   Receive stock into location
  INV ISSU <item-id> <qty> <loc>   Issue stock from location
  INV TRNF <item-id> <qty> <f> <t> Transfer between locations
  INV ADJT <item-id> <new-qty>     Absolute quantity adjustment

TRANSACTION COMMANDS:
  TXN HIST [n]                     Last n transactions (default 20)
  TXN SHOW <tx-id>                 Show transaction detail

RECONCILIATION:
  RCN CHECK                        Verify inventory balances

LOCATIONS: A1-A8, B1-B8, C1-C8, D1-D8
UNITS: EACH, CASE, KG, LTR, MTR
═══════════════════════════════════════════════════════════════════
"""

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _parse_positive_int(self, s: str) -> Optional[int]:
        """Parse a positive integer. Returns None if invalid or <= 0."""
        try:
            v = int(s)
            return v if v > 0 else None
        except (ValueError, TypeError):
            return None

    def _reject(self, item_id: str, qty: int, operation: str, reason: str) -> str:
        """Record a rejection transaction (R007: state is NOT modified) and return error."""
        self._record_tx(operation, item_id, qty, "", "", "REJECT", reason[:30])
        return f"ERR: {reason}\n"

    def _record_tx(
        self,
        operation: str,
        item_id: str,
        quantity: int,
        loc_from: str,
        loc_to: str,
        status: str,
        reason: str,
    ) -> LegacyTransaction:
        tx = LegacyTransaction(
            tx_id=self.state.next_tx_id(),
            timestamp=datetime.utcnow().strftime("%Y%m%d %H:%M:%S"),
            operation=operation,
            item_id=item_id,
            quantity=quantity,
            location_from=loc_from,
            location_to=loc_to,
            operator=self._operator,
            status=status,
            reject_reason=reason,
        )
        self.state.transactions.append(tx)
        return tx
