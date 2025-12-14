"""
Expense management routes.
"""

from typing import List
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.expense_service import ExpenseService
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseUpdate,
    ExpenseResponse,
    ExpenseDetailResponse,
)

router = APIRouter(prefix="/expenses", tags=["Expenses"])


@router.post("/", response_model=ExpenseDetailResponse, status_code=201)
async def create_expense(
    expense_data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new expense.
    
    - **group_id**: Optional group ID (null for non-group expenses)
    - **description**: Expense description
    - **amount**: Total expense amount
    - **currency**: Currency code (default: INR)
    - **paid_by_id**: User who paid
    - **split_type**: "equal", "exact", or "percentage"
    - **splits**: List of splits with user_id and amounts
    """
    expense_service = ExpenseService(db)
    expense = expense_service.create(expense_data, current_user.id)
    return expense_service.get_by_id(expense.id, include_splits=True)


@router.get("/", response_model=List[ExpenseResponse])
async def list_user_expenses(
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all expenses involving the current user."""
    expense_service = ExpenseService(db)
    return expense_service.get_user_expenses(current_user.id, limit, offset)


@router.get("/group/{group_id}", response_model=List[ExpenseResponse])
async def list_group_expenses(
    group_id: str,
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all expenses for a specific group."""
    expense_service = ExpenseService(db)
    return expense_service.get_group_expenses(
        uuid.UUID(group_id),
        current_user.id,
        limit,
        offset
    )


@router.get("/{expense_id}", response_model=ExpenseDetailResponse)
async def get_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get expense details including splits."""
    from fastapi import HTTPException, status
    
    expense_service = ExpenseService(db)
    expense = expense_service.get_by_id(
        uuid.UUID(expense_id),
        include_splits=True
    )
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    # Verify user is involved in this expense
    is_involved = (
        expense.paid_by_id == current_user.id or
        expense.created_by_id == current_user.id or
        any(s.user_id == current_user.id for s in expense.splits)
    )
    
    if not is_involved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not involved in this expense"
        )
    
    return expense


@router.put("/{expense_id}", response_model=ExpenseDetailResponse)
async def update_expense(
    expense_id: str,
    update_data: ExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update an expense (creator only).
    
    - **description**: New description
    - **amount**: New amount
    - **paid_by_id**: New payer
    - **split_type**: New split type
    - **splits**: New split configuration
    """
    expense_service = ExpenseService(db)
    expense = expense_service.update(
        uuid.UUID(expense_id),
        update_data,
        current_user.id
    )
    return expense_service.get_by_id(expense.id, include_splits=True)


@router.delete("/{expense_id}", status_code=204)
async def delete_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an expense (creator only)."""
    expense_service = ExpenseService(db)
    expense_service.delete(uuid.UUID(expense_id), current_user.id)
    return None
