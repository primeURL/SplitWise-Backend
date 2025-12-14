"""
Settlement and balance related Pydantic schemas.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel, Field

from app.models.settlement import PaymentMethod, SettlementStatus
from app.schemas.user import UserSearchResponse


# ==================== Settlement Schemas ====================

class SettlementCreate(BaseModel):
    """Schema for creating a settlement."""
    payee_id: uuid.UUID
    group_id: Optional[uuid.UUID] = None
    amount: Decimal = Field(..., gt=0)
    payment_method: PaymentMethod = PaymentMethod.CASH
    payment_reference: Optional[str] = Field(None, max_length=255)


class SettlementResponse(BaseModel):
    """Schema for settlement response data."""
    id: uuid.UUID
    payer: UserSearchResponse
    payee: UserSearchResponse
    group_id: Optional[uuid.UUID] = None
    amount: Decimal
    payment_method: PaymentMethod
    payment_reference: Optional[str] = None
    status: SettlementStatus
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== Balance Schemas ====================

class UserBalance(BaseModel):
    """Balance with a specific user."""
    user: UserSearchResponse
    amount: Decimal  # Positive = they owe you, Negative = you owe them

    class Config:
        from_attributes = True


class GroupBalance(BaseModel):
    """Balance within a group."""
    group_id: uuid.UUID
    group_name: str
    total_balance: Decimal
    balances: List[UserBalance] = []


class BalanceResponse(BaseModel):
    """Schema for overall balance response."""
    total_balance: Decimal  # Positive = you are owed, Negative = you owe
    you_owe: Decimal
    you_are_owed: Decimal
    group_balances: List[GroupBalance] = []
    friend_balances: List[UserBalance] = []


class SettlementSuggestion(BaseModel):
    """Suggested settlement to minimize transactions."""
    payer: UserSearchResponse
    payee: UserSearchResponse
    amount: Decimal
    group_id: Optional[uuid.UUID] = None

    class Config:
        from_attributes = True
