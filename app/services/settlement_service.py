"""
Settlement service for balance calculation and settlement operations.
"""

from typing import List, Dict
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.settlement import Settlement, SettlementStatus
from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group, GroupMember
from app.models.user import User
from app.schemas.settlement import (
    SettlementCreate,
    BalanceResponse,
    GroupBalance,
    UserBalance,
    SettlementSuggestion,
)
from app.schemas.user import UserSearchResponse
from app.utils.split_calculator import SplitCalculator


class SettlementService:
    """
    Service class for settlement and balance operations.
    Follows Single Responsibility Principle - handles only settlement logic.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_settlement(
        self,
        settlement_data: SettlementCreate,
        payer_id: uuid.UUID
    ) -> Settlement:
        """
        Record a settlement between users.
        
        Args:
            settlement_data: Settlement data
            payer_id: User making the payment
            
        Returns:
            Created Settlement instance
        """
        # Verify payee exists
        payee = self.db.query(User).filter(
            User.id == settlement_data.payee_id
        ).first()
        
        if not payee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payee not found"
            )
        
        # If group settlement, verify both users are group members
        if settlement_data.group_id:
            payer_member = self.db.query(GroupMember).filter(
                GroupMember.group_id == settlement_data.group_id,
                GroupMember.user_id == payer_id
            ).first()
            
            payee_member = self.db.query(GroupMember).filter(
                GroupMember.group_id == settlement_data.group_id,
                GroupMember.user_id == settlement_data.payee_id
            ).first()
            
            if not payer_member or not payee_member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Both users must be members of the group"
                )
        
        if payer_id == settlement_data.payee_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot settle with yourself"
            )
        
        # Validate settlement amount
        if settlement_data.amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Settlement amount must be positive"
            )
        
        # Determine initial status based on payment method
        initial_status = SettlementStatus.COMPLETED
        if settlement_data.payment_method in ["razorpay", "phonepe"]:
            # Payment gateway settlements start as pending
            initial_status = SettlementStatus.PENDING
        
        settlement = Settlement(
            payer_id=payer_id,
            payee_id=settlement_data.payee_id,
            group_id=settlement_data.group_id,
            amount=settlement_data.amount,
            payment_method=settlement_data.payment_method,
            payment_reference=settlement_data.payment_reference,
            status=initial_status
        )
        
        self.db.add(settlement)
        self.db.commit()
        self.db.refresh(settlement)
        
        return settlement
    
    def get_settlement_history(
        self,
        user_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[Settlement]:
        """
        Get settlement history for a user.
        
        Args:
            user_id: User ID
            limit: Maximum results
            offset: Pagination offset
            
        Returns:
            List of Settlement instances
        """
        from sqlalchemy import or_
        
        return self.db.query(Settlement).options(
            joinedload(Settlement.payer),
            joinedload(Settlement.payee)
        ).filter(
            or_(
                Settlement.payer_id == user_id,
                Settlement.payee_id == user_id
            )
        ).order_by(
            Settlement.created_at.desc()
        ).offset(offset).limit(limit).all()
    
    def get_user_balances(self, user_id: uuid.UUID) -> BalanceResponse:
        """
        Get overall balance summary for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            BalanceResponse with all balance information
        """
        # Get all groups user is in
        groups = self.db.query(Group).join(
            GroupMember
        ).filter(
            GroupMember.user_id == user_id
        ).all()
        
        group_balances = []
        all_user_balances: Dict[uuid.UUID, Decimal] = {}
        
        for group in groups:
            group_balance = self._calculate_group_balances(group.id, user_id)
            if group_balance.balances:  # Only include if there are balances
                group_balances.append(group_balance)
            
            # Aggregate user balances
            for ub in group_balance.balances:
                if ub.user.id not in all_user_balances:
                    all_user_balances[ub.user.id] = Decimal("0.00")
                all_user_balances[ub.user.id] += ub.amount
        
        # Calculate totals
        total_owed = sum(
            b for b in all_user_balances.values() if b > 0
        )
        total_owe = abs(sum(
            b for b in all_user_balances.values() if b < 0
        ))
        
        # Get friend balances outside groups
        friend_balances = self._calculate_non_group_balances(user_id)
        
        # Update totals with friend balances
        for fb in friend_balances:
            if fb.amount > 0:
                total_owed += fb.amount
            else:
                total_owe += abs(fb.amount)
            # Add to all_user_balances to avoid double counting
            if fb.user.id not in all_user_balances:
                all_user_balances[fb.user.id] = fb.amount
        
        return BalanceResponse(
            total_balance=total_owed - total_owe,
            you_owe=total_owe,
            you_are_owed=total_owed,
            group_balances=group_balances,
            friend_balances=friend_balances
        )
    
    def get_group_settlement_suggestions(
        self,
        group_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> List[SettlementSuggestion]:
        """
        Get settlement suggestions for a group to minimize transactions.
        
        Args:
            group_id: Group ID
            user_id: User requesting
            
        Returns:
            List of SettlementSuggestion
        """
        # Verify membership
        is_member = self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()
        
        if not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group"
            )
        
        # Get all expenses and settlements for the group
        expenses = self._get_group_expense_data(group_id)
        settlements = self._get_group_settlement_data(group_id)
        
        # Get all member IDs
        members = self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id
        ).all()
        member_ids = [m.user_id for m in members]
        
        # Calculate net balances
        balances = SplitCalculator.calculate_net_balances(expenses, member_ids)
        
        # Adjust for existing settlements
        for settlement in settlements:
            if settlement["status"] == SettlementStatus.COMPLETED:
                # When someone pays a settlement, their debt decreases
                balances[settlement["payer_id"]] -= settlement["amount"]
                # When someone receives a settlement, their credit decreases
                balances[settlement["payee_id"]] += settlement["amount"]
        
        # Get simplified debts
        suggestions = SplitCalculator.calculate_simplified_debts(balances)
        
        # Convert to response format with user details
        result = []
        for suggestion in suggestions:
            payer = self.db.query(User).filter(
                User.id == suggestion.payer_id
            ).first()
            payee = self.db.query(User).filter(
                User.id == suggestion.payee_id
            ).first()
            
            if payer and payee:
                result.append(SettlementSuggestion(
                    payer=UserSearchResponse.model_validate(payer),
                    payee=UserSearchResponse.model_validate(payee),
                    amount=suggestion.amount,
                    group_id=group_id
                ))
        
        return result
    
    def get_overall_settlement_suggestions(
        self,
        user_id: uuid.UUID
    ) -> List[SettlementSuggestion]:
        """
        Get all settlement suggestions involving the user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of SettlementSuggestion
        """
        # Get all groups user is in
        groups = self.db.query(Group).join(
            GroupMember
        ).filter(
            GroupMember.user_id == user_id
        ).all()
        
        all_suggestions = []
        for group in groups:
            try:
                suggestions = self.get_group_settlement_suggestions(
                    group.id, user_id
                )
                # Filter to only show suggestions involving the user
                for s in suggestions:
                    if s.payer.id == user_id or s.payee.id == user_id:
                        all_suggestions.append(s)
            except HTTPException:
                continue
        
        return all_suggestions
    
    # ==================== Helper Methods ====================
    
    def _calculate_group_balances(
        self,
        group_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> GroupBalance:
        """Calculate balances within a group for a user."""
        group = self.db.query(Group).filter(Group.id == group_id).first()
        if not group:
            return GroupBalance(
                group_id=group_id,
                group_name="Unknown",
                total_balance=Decimal("0.00"),
                balances=[]
            )
        
        # Get all expenses in group
        expenses = self._get_group_expense_data(group_id)
        
        # Get all members
        members = self.db.query(GroupMember).options(
            joinedload(GroupMember.user)
        ).filter(
            GroupMember.group_id == group_id
        ).all()
        
        member_ids = [m.user_id for m in members]
        
        # Calculate net balances
        all_balances = SplitCalculator.calculate_net_balances(expenses, member_ids)
        
        # Get settlements and adjust
        settlements = self._get_group_settlement_data(group_id)
        for settlement in settlements:
            if settlement["status"] == SettlementStatus.COMPLETED:
                # When someone pays a settlement, their debt decreases
                all_balances[settlement["payer_id"]] -= settlement["amount"]
                # When someone receives a settlement, their credit decreases  
                all_balances[settlement["payee_id"]] += settlement["amount"]
        
        # Calculate user's balance with each other member
        user_balances = []
        total = Decimal("0.00")
        
        for member in members:
            if member.user_id != user_id:
                # Calculate balance between user and this member
                balance = SplitCalculator.calculate_balance_between_users(
                    expenses, user_id, member.user_id
                )
                
                # Adjust for settlements
                for settlement in settlements:
                    if settlement["status"] == SettlementStatus.COMPLETED:
                        if (settlement["payer_id"] == user_id and 
                            settlement["payee_id"] == member.user_id):
                            # User paid member, so user's balance with member decreases
                            balance -= settlement["amount"]
                        elif (settlement["payer_id"] == member.user_id and 
                              settlement["payee_id"] == user_id):
                            # Member paid user, so user's balance with member increases
                            balance += settlement["amount"]
                
                if balance != Decimal("0.00"):
                    user_balances.append(UserBalance(
                        user=UserSearchResponse.model_validate(member.user),
                        amount=balance
                    ))
                    total += balance
        
        return GroupBalance(
            group_id=group_id,
            group_name=group.name,
            total_balance=total,
            balances=user_balances
        )
    
    def _calculate_non_group_balances(
        self,
        user_id: uuid.UUID
    ) -> List[UserBalance]:
        """Calculate balances from non-group expenses."""
        # Get non-group expenses involving user
        expenses = self.db.query(Expense).join(
            ExpenseSplit
        ).filter(
            Expense.group_id.is_(None),
            ExpenseSplit.user_id == user_id
        ).all()
        
        # For now, return empty list
        # This would require additional logic for direct friend expenses
        return []
    
    def _get_group_expense_data(self, group_id: uuid.UUID) -> List[Dict]:
        """Get expense data for calculations."""
        expenses = self.db.query(Expense).options(
            joinedload(Expense.splits)
        ).filter(
            Expense.group_id == group_id
        ).all()
        
        return [
            {
                "paid_by_id": e.paid_by_id,
                "amount": e.amount,
                "splits": [
                    {"user_id": s.user_id, "owed_amount": s.owed_amount}
                    for s in e.splits
                ]
            }
            for e in expenses
        ]
    
    def _get_group_settlement_data(self, group_id: uuid.UUID) -> List[Dict]:
        """Get settlement data for calculations."""
        settlements = self.db.query(Settlement).filter(
            Settlement.group_id == group_id
        ).all()
        
        return [
            {
                "payer_id": s.payer_id,
                "payee_id": s.payee_id,
                "amount": s.amount,
                "status": s.status
            }
            for s in settlements
        ]
