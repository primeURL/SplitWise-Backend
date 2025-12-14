"""
Settlement and balance routes.
"""

from typing import List
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.settlement_service import SettlementService
from app.schemas.settlement import (
    SettlementCreate,
    SettlementResponse,
    BalanceResponse,
    SettlementSuggestion,
)

router = APIRouter(prefix="/settlements", tags=["Settlements"])


@router.post("/", response_model=SettlementResponse, status_code=201)
async def create_settlement(
    settlement_data: SettlementCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Record a settlement payment.
    
    - **payee_id**: User receiving the payment
    - **group_id**: Optional group context
    - **amount**: Settlement amount
    - **payment_method**: "cash", "upi", "bank_transfer", "razorpay", "phonepe"
    - **payment_reference**: Optional transaction reference
    """
    settlement_service = SettlementService(db)
    return settlement_service.create_settlement(settlement_data, current_user.id)

@router.get("/balances", response_model=BalanceResponse)
async def get_balances(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get overall balance summary.
    
    Returns:
    - Total balance (positive = you are owed, negative = you owe)
    - Breakdown by groups and friends
    """
    settlement_service = SettlementService(db)
    return settlement_service.get_user_balances(current_user.id)


@router.get("/suggestions", response_model=List[SettlementSuggestion])
async def get_settlement_suggestions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get overall settlement suggestions to minimize transactions.
    
    Returns simplified debt suggestions involving the current user.
    """
    settlement_service = SettlementService(db)
    return settlement_service.get_overall_settlement_suggestions(current_user.id)


@router.get("/group/{group_id}/suggestions", response_model=List[SettlementSuggestion])
async def get_group_settlement_suggestions(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get settlement suggestions for a specific group.
    
    Uses simplified debt algorithm to minimize number of transactions.
    """
    settlement_service = SettlementService(db)
    return settlement_service.get_group_settlement_suggestions(
        uuid.UUID(group_id),
        current_user.id
    )





@router.get("/history", response_model=List[SettlementResponse])
async def get_settlement_history(
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get settlement history for the current user."""
    settlement_service = SettlementService(db)
    return settlement_service.get_settlement_history(
        current_user.id,
        limit,
        offset
    )
