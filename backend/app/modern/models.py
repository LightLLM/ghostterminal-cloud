"""Modern engine data models — Pydantic typed models."""
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum


class OperationType(str, Enum):
    RECV = "RECV"
    ISSU = "ISSU"
    TRNF = "TRNF"
    ADJT = "ADJT"


class TransactionStatus(str, Enum):
    OK = "OK"
    REJECT = "REJECT"


class InventoryItem(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=16)
    description: str = Field(default="", max_length=60)
    unit: str = Field(default="EACH")
    location: str = Field(..., min_length=2, max_length=4)
    quantity: int = Field(default=0, ge=0)
    reorder_point: int = Field(default=0, ge=0)
    max_quantity: int = Field(default=9999, ge=0)

    model_config = {"frozen": False}


class Transaction(BaseModel):
    tx_id: str
    timestamp: datetime
    operation: OperationType
    item_id: str
    quantity: int
    location_from: Optional[str] = None
    location_to: Optional[str] = None
    operator: str = "SYS001"
    status: TransactionStatus
    reject_reason: Optional[str] = None

    model_config = {"frozen": True}


class ReceiveRequest(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=16)
    quantity: int = Field(..., gt=0, description="Must be positive")
    location: str = Field(..., min_length=2, max_length=4)
    operator: str = Field(default="SYS001")


class IssueRequest(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=16)
    quantity: int = Field(..., gt=0, description="Must be positive")
    location: str = Field(..., min_length=2, max_length=4)
    operator: str = Field(default="SYS001")


class TransferRequest(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=16)
    quantity: int = Field(..., gt=0, description="Must be positive")
    location_from: str = Field(..., min_length=2, max_length=4)
    location_to: str = Field(..., min_length=2, max_length=4)
    operator: str = Field(default="SYS001")


class AdjustRequest(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=16)
    new_quantity: int = Field(..., ge=0, description="Must be non-negative")
    operator: str = Field(default="SYS001")


class OperationResult(BaseModel):
    success: bool
    tx_id: Optional[str] = None
    message: str
    item_id: Optional[str] = None
    quantity_before: Optional[int] = None
    quantity_after: Optional[int] = None
    reject_reason: Optional[str] = None


class ReconciliationResult(BaseModel):
    total_transactions: int
    accepted: int
    rejected: int
    anomalies: list[str]
    status: str
