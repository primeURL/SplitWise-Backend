"""
Split calculation utilities for expense sharing.
Implements algorithms for equal, exact, and percentage-based splits.
Also includes simplified debt calculation to minimize transactions.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Tuple
from uuid import UUID
from dataclasses import dataclass


@dataclass
class SplitResult:
    """Result of a split calculation."""
    user_id: UUID
    owed_amount: Decimal


@dataclass
class SettlementSuggestion:
    """Suggested settlement transaction."""
    payer_id: UUID
    payee_id: UUID
    amount: Decimal


class SplitCalculator:
    """
    Calculator for expense splits and settlement suggestions.
    Implements various split strategies following the Strategy pattern.
    """
    
    @staticmethod
    def round_amount(amount: Decimal) -> Decimal:
        """Round amount to 2 decimal places."""
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    @classmethod
    def calculate_equal_split(
        cls,
        total_amount: Decimal,
        participant_ids: List[UUID]
    ) -> List[SplitResult]:
        """
        Calculate equal split among participants.
        
        Args:
            total_amount: Total expense amount
            participant_ids: List of user IDs to split among
            
        Returns:
            List of SplitResult with owed amounts
        """
        if not participant_ids:
            return []
        
        num_participants = len(participant_ids)
        base_amount = cls.round_amount(total_amount / num_participants)
        
        # Handle rounding difference
        total_split = base_amount * num_participants
        difference = total_amount - total_split
        
        results = []
        for i, user_id in enumerate(participant_ids):
            amount = base_amount
            # Add rounding difference to first participant
            if i == 0:
                amount += difference
            results.append(SplitResult(user_id=user_id, owed_amount=amount))
        
        return results
    
    @classmethod
    def calculate_exact_split(
        cls,
        splits: List[Tuple[UUID, Decimal]]
    ) -> List[SplitResult]:
        """
        Calculate split with exact amounts specified.
        
        Args:
            splits: List of (user_id, amount) tuples
            
        Returns:
            List of SplitResult with owed amounts
        """
        return [
            SplitResult(user_id=user_id, owed_amount=cls.round_amount(amount))
            for user_id, amount in splits
        ]
    
    @classmethod
    def calculate_percentage_split(
        cls,
        total_amount: Decimal,
        percentages: List[Tuple[UUID, float]]
    ) -> List[SplitResult]:
        """
        Calculate split based on percentages.
        
        Args:
            total_amount: Total expense amount
            percentages: List of (user_id, percentage) tuples
            
        Returns:
            List of SplitResult with owed amounts
        """
        if not percentages:
            return []
        
        results = []
        total_calculated = Decimal("0.00")
        
        for i, (user_id, percentage) in enumerate(percentages):
            amount = cls.round_amount(
                total_amount * Decimal(str(percentage)) / Decimal("100")
            )
            total_calculated += amount
            results.append(SplitResult(user_id=user_id, owed_amount=amount))
        
        # Adjust for rounding errors
        if results:
            difference = total_amount - total_calculated
            results[0] = SplitResult(
                user_id=results[0].user_id,
                owed_amount=results[0].owed_amount + difference
            )
        
        return results
    
    @classmethod
    def calculate_net_balances(
        cls,
        expenses: List[Dict],
        user_ids: List[UUID]
    ) -> Dict[UUID, Decimal]:
        """
        Calculate net balance for each user.
        
        Args:
            expenses: List of expense dicts with 'paid_by_id' and 'splits'
            user_ids: List of user IDs to calculate balances for
            
        Returns:
            Dict mapping user_id to net balance
            Positive = owed money, Negative = owes money
        """
        balances: Dict[UUID, Decimal] = {uid: Decimal("0.00") for uid in user_ids}
        
        for expense in expenses:
            paid_by = expense["paid_by_id"]
            total_paid = expense.get("amount", Decimal("0.00"))
            
            # Add what they paid
            if paid_by in balances:
                balances[paid_by] += total_paid
            
            # Subtract what each person owes
            for split in expense.get("splits", []):
                user_id = split["user_id"]
                owed = split["owed_amount"]
                if user_id in balances:
                    balances[user_id] -= owed
        
        return balances
    
    @classmethod
    def calculate_simplified_debts(
        cls,
        balances: Dict[UUID, Decimal]
    ) -> List[SettlementSuggestion]:
        """
        Calculate simplified debts to minimize number of transactions.
        Uses greedy algorithm to match largest creditor with largest debtor.
        
        Args:
            balances: Dict mapping user_id to net balance
            
        Returns:
            List of SettlementSuggestion for optimal settlements
        """
        # Separate creditors and debtors
        creditors: List[Tuple[UUID, Decimal]] = []
        debtors: List[Tuple[UUID, Decimal]] = []
        
        for user_id, balance in balances.items():
            rounded = cls.round_amount(balance)
            if rounded > Decimal("0.00"):
                creditors.append((user_id, rounded))
            elif rounded < Decimal("0.00"):
                debtors.append((user_id, abs(rounded)))
        
        # Sort by amount (descending)
        creditors.sort(key=lambda x: x[1], reverse=True)
        debtors.sort(key=lambda x: x[1], reverse=True)
        
        settlements: List[SettlementSuggestion] = []
        
        # Greedy matching
        creditor_idx = 0
        debtor_idx = 0
        
        while creditor_idx < len(creditors) and debtor_idx < len(debtors):
            creditor_id, credit_amount = creditors[creditor_idx]
            debtor_id, debt_amount = debtors[debtor_idx]
            
            # Settlement amount is minimum of credit and debt
            settlement_amount = min(credit_amount, debt_amount)
            
            if settlement_amount > Decimal("0.00"):
                settlements.append(SettlementSuggestion(
                    payer_id=debtor_id,
                    payee_id=creditor_id,
                    amount=cls.round_amount(settlement_amount)
                ))
            
            # Update remaining amounts
            creditors[creditor_idx] = (creditor_id, credit_amount - settlement_amount)
            debtors[debtor_idx] = (debtor_id, debt_amount - settlement_amount)
            
            # Move to next if settled
            if creditors[creditor_idx][1] <= Decimal("0.00"):
                creditor_idx += 1
            if debtors[debtor_idx][1] <= Decimal("0.00"):
                debtor_idx += 1
        
        return settlements
    
    @classmethod
    def calculate_balance_between_users(
        cls,
        expenses: List[Dict],
        user_id: UUID,
        other_user_id: UUID
    ) -> Decimal:
        """
        Calculate the balance between two specific users.
        
        Args:
            expenses: List of expense dicts
            user_id: First user
            other_user_id: Second user
            
        Returns:
            Positive = other_user owes user, Negative = user owes other_user
        """
        balance = Decimal("0.00")
        
        for expense in expenses:
            paid_by = expense["paid_by_id"]
            
            for split in expense.get("splits", []):
                split_user = split["user_id"]
                owed = split["owed_amount"]
                
                # If user paid and other_user owes
                if paid_by == user_id and split_user == other_user_id:
                    balance += owed
                # If other_user paid and user owes
                elif paid_by == other_user_id and split_user == user_id:
                    balance -= owed
        
        return cls.round_amount(balance)
