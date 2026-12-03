"""Legacy data models — fixed-width record representation.

These models mirror the original PHANTOM-9000 data structures.
They use string-padded fields to simulate fixed-width record storage.
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class LegacyItem:
    """Fixed-width inventory item record (simulates legacy flat-file storage)."""
    item_id: str          # 8 chars, left-justified, zero-padded
    description: str      # 30 chars, left-justified
    unit: str             # 4 chars (EACH, CASE, KG, LTR, MTR)
    location: str         # 6 chars (warehouse-bay: A1-A9, B1-B9, etc.)
    quantity: int         # signed integer
    reorder_point: int    # minimum stock level
    max_quantity: int     # maximum stock level

    def to_record(self) -> str:
        """Render as a fixed-width terminal record line."""
        return (
            f"{self.item_id:<10} "
            f"{self.description[:30]:<30} "
            f"{self.unit:<4} "
            f"{self.location:<6} "
            f"{self.quantity:>8} "
            f"{self.reorder_point:>6} "
            f"{self.max_quantity:>6}"
        )


@dataclass
class LegacyTransaction:
    """Transaction record — append-only audit log entry."""
    tx_id: str            # TX-YYYYMMDD-NNNN format
    timestamp: str        # YYYYMMDD HH:MM:SS
    operation: str        # RECV, ISSU, TRNF, ADJT, RJCT
    item_id: str
    quantity: int
    location_from: str    # blank for RECV
    location_to: str      # blank for ISSU
    operator: str         # 6-char operator code
    status: str           # OK, REJECT
    reject_reason: str    # blank if OK

    def to_record(self) -> str:
        """Render as a fixed-width transaction log line."""
        return (
            f"{self.tx_id:<18}"
            f"{self.timestamp:<17}"
            f"{self.operation:<4}"
            f"{self.item_id:<8}"
            f"{self.quantity:>8}"
            f"{self.location_from:<6}"
            f"{self.location_to:<6}"
            f"{self.operator:<6}"
            f"{self.status:<6}"
            f"{self.reject_reason:<30}"
        )


@dataclass
class LegacyState:
    """Complete state of a PHANTOM-9000 terminal session."""
    items: dict = field(default_factory=dict)           # item_id -> LegacyItem
    transactions: list = field(default_factory=list)    # LegacyTransaction list
    tx_counter: int = 0
    session_date: str = ""

    def next_tx_id(self) -> str:
        self.tx_counter += 1
        date = self.session_date or datetime.utcnow().strftime("%Y%m%d")
        return f"TX-{date}-{self.tx_counter:04d}"
