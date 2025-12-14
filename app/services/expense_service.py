"""
Expense service for expense and split operations.
"""

from typing import List, Optional
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.expense import Expense, ExpenseSplit, SplitType
from app.models.group import GroupMember
from app.schemas.expense import ExpenseCreate, ExpenseUpdate
from app.utils.split_calculator import SplitCalculator


class ExpenseService:
    """
    Service class for expense-related operations.
    Follows Single Responsibility Principle - handles only expense logic.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(
        self,
        expense_data: ExpenseCreate,
        creator_id: uuid.UUID
    ) -> Expense:
        """
        Create a new expense with splits.
        
        Args:
            expense_data: Expense creation data
            creator_id: User creating the expense
            
        Returns:
            Created Expense instance
        """
        # Validate group membership if group expense
        if expense_data.group_id:
            if not self._is_group_member(expense_data.group_id, creator_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not a member of this group"
                )
        
        # Create expense
        expense = Expense(
            group_id=expense_data.group_id,
            description=expense_data.description,
            amount=expense_data.amount,
            currency=expense_data.currency,
            paid_by_id=expense_data.paid_by_id,
            split_type=expense_data.split_type,
            created_by_id=creator_id
        )
        
        self.db.add(expense)
        self.db.flush()  # Get expense ID
        
        # Calculate and create splits
        splits = self._calculate_splits(expense_data, expense.id)
        for split in splits:
            self.db.add(split)
        
        self.db.commit()
        self.db.refresh(expense)
        
        return expense
    
    def get_by_id(
        self,
        expense_id: uuid.UUID,
        include_splits: bool = False
    ) -> Optional[Expense]:
        """Get expense by ID."""
        query = self.db.query(Expense).filter(Expense.id == expense_id)
        
        if include_splits:
            query = query.options(
                joinedload(Expense.splits).joinedload(ExpenseSplit.user),
                joinedload(Expense.paid_by),
                joinedload(Expense.created_by)
            )
        
        return query.first()
    
    def get_group_expenses(
        self,
        group_id: uuid.UUID,
        user_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[Expense]:
        """
        Get expenses for a group.
        
        Args:
            group_id: Group ID
            user_id: User requesting
            limit: Maximum results
            offset: Pagination offset
            
        Returns:
            List of Expense instances
        """
        if not self._is_group_member(group_id, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group"
            )
        
        return self.db.query(Expense).options(
            joinedload(Expense.paid_by)
        ).filter(
            Expense.group_id == group_id
        ).order_by(
            Expense.created_at.desc()
        ).offset(offset).limit(limit).all()
    
    def get_user_expenses(
        self,
        user_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[Expense]:
        """
        Get all expenses involving a user.
        
        Args:
            user_id: User ID
            limit: Maximum results
            offset: Pagination offset
            
        Returns:
            List of Expense instances
        """
        return self.db.query(Expense).options(
            joinedload(Expense.paid_by)
        ).join(
            ExpenseSplit,
            ExpenseSplit.expense_id == Expense.id
        ).filter(
            ExpenseSplit.user_id == user_id
        ).order_by(
            Expense.created_at.desc()
        ).distinct().offset(offset).limit(limit).all()
    
    def update(
        self,
        expense_id: uuid.UUID,
        update_data: ExpenseUpdate,
        user_id: uuid.UUID
    ) -> Expense:
        """
        Update an expense.
        
        Args:
            expense_id: Expense ID
            update_data: Fields to update
            user_id: User making the update
            
        Returns:
            Updated Expense instance
        """
        expense = self.get_by_id(expense_id, include_splits=True)
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
        
        # Only creator can update
        if expense.created_by_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the creator can update this expense"
            )
        
        # Update basic fields
        update_dict = update_data.model_dump(
            exclude_unset=True,
            exclude={"splits"}
        )
        
        for field, value in update_dict.items():
            setattr(expense, field, value)
        
        # If splits are updated, recalculate
        if update_data.splits is not None:
            # Delete existing splits
            self.db.query(ExpenseSplit).filter(
                ExpenseSplit.expense_id == expense_id
            ).delete()
            
            # Create new split data for calculation
            expense_create_data = ExpenseCreate(
                description=expense.description,
                amount=update_data.amount or expense.amount,
                split_type=update_data.split_type or expense.split_type,
                paid_by_id=expense.paid_by_id,
                splits=update_data.splits
            )
            
            new_splits = self._calculate_splits(expense_create_data, expense_id)
            for split in new_splits:
                self.db.add(split)
        
        self.db.commit()
        self.db.refresh(expense)
        
        return expense
    
    def delete(self, expense_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """
        Delete an expense.
        
        Args:
            expense_id: Expense ID
            user_id: User making the deletion
        """
        expense = self.get_by_id(expense_id)
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
        
        # Only creator can delete
        if expense.created_by_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the creator can delete this expense"
            )
        
        self.db.delete(expense)
        self.db.commit()
    
    # ==================== Helper Methods ====================
    
    def _calculate_splits(
        self,
        expense_data: ExpenseCreate,
        expense_id: uuid.UUID
    ) -> List[ExpenseSplit]:
        """Calculate expense splits based on split type."""
        splits = []
        
        if expense_data.split_type == SplitType.EQUAL:
            # Equal split among all participants
            participant_ids = [s.user_id for s in expense_data.splits]
            if not participant_ids:
                # Default to just the payer
                participant_ids = [expense_data.paid_by_id]
            
            split_results = SplitCalculator.calculate_equal_split(
                expense_data.amount,
                participant_ids
            )
            
            for result in split_results:
                split = ExpenseSplit(
                    expense_id=expense_id,
                    user_id=result.user_id,
                    owed_amount=result.owed_amount,
                    paid_amount=Decimal("0.00")
                )
                # If this user paid, mark their contribution
                if result.user_id == expense_data.paid_by_id:
                    split.paid_amount = expense_data.amount
                splits.append(split)
        
        elif expense_data.split_type == SplitType.EXACT:
            # Exact amounts specified
            for split_data in expense_data.splits:
                if split_data.owed_amount is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Exact split requires owed_amount for each participant"
                    )
                
                split = ExpenseSplit(
                    expense_id=expense_id,
                    user_id=split_data.user_id,
                    owed_amount=split_data.owed_amount,
                    paid_amount=split_data.paid_amount
                )
                splits.append(split)
        
        elif expense_data.split_type == SplitType.PERCENTAGE:
            # Percentage-based split
            percentages = [
                (s.user_id, s.percentage or 0)
                for s in expense_data.splits
            ]
            
            split_results = SplitCalculator.calculate_percentage_split(
                expense_data.amount,
                percentages
            )
            
            for result in split_results:
                split = ExpenseSplit(
                    expense_id=expense_id,
                    user_id=result.user_id,
                    owed_amount=result.owed_amount,
                    paid_amount=Decimal("0.00")
                )
                if result.user_id == expense_data.paid_by_id:
                    split.paid_amount = expense_data.amount
                splits.append(split)
        
        return splits
    
    def _is_group_member(self, group_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Check if user is a member of the group."""
        return self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first() is not None
