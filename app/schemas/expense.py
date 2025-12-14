"""
Expense related Pydantic schemas.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator

from app.models.expense import SplitType
from app.schemas.user import UserSearchResponse


# ==================== Expense Split Schemas ====================

class ExpenseSplitCreate(BaseModel):
    """Schema for creating an expense split."""
    user_id: uuid.UUID
    owed_amount: Optional[Decimal] = None  # For exact split
    percentage: Optional[float] = None  # For percentage split
    paid_amount: Decimal = Field(default=Decimal("0.00"))


class ExpenseSplitResponse(BaseModel):
    """Schema for expense split response data."""
    id: uuid.UUID
    user: UserSearchResponse
    owed_amount: Decimal
    paid_amount: Decimal

    class Config:
        from_attributes = True


# ==================== Expense Schemas ====================

class ExpenseCreate(BaseModel):
    """Schema for creating an expense."""
    group_id: Optional[uuid.UUID] = None
    description: str = Field(..., min_length=1, max_length=255)
    amount: Decimal = Field(..., gt=0)
    currency: str = Field(default="INR", max_length=3)
    paid_by_id: uuid.UUID
    split_type: SplitType = SplitType.EQUAL
    splits: List[ExpenseSplitCreate] = Field(default_factory=list)

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v


class ExpenseUpdate(BaseModel):
    """Schema for updating an expense."""
    description: Optional[str] = Field(None, min_length=1, max_length=255)
    amount: Optional[Decimal] = Field(None, gt=0)
    paid_by_id: Optional[uuid.UUID] = None
    split_type: Optional[SplitType] = None
    splits: Optional[List[ExpenseSplitCreate]] = None


class ExpenseResponse(BaseModel):
    """Schema for expense response data (list view)."""
    id: uuid.UUID
    description: str
    amount: Decimal
    currency: str
    paid_by: UserSearchResponse
    split_type: SplitType
    created_at: datetime

    class Config:
        from_attributes = True


class ExpenseDetailResponse(BaseModel):
    """Schema for detailed expense response."""
    id: uuid.UUID
    group_id: Optional[uuid.UUID] = None
    description: str
    amount: Decimal
    currency: str
    paid_by: UserSearchResponse
    created_by: UserSearchResponse
    split_type: SplitType
    splits: List[ExpenseSplitResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
