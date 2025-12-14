"""
Expense and ExpenseSplit models for transaction management.
"""

import uuid
import enum
from datetime import datetime
from decimal import Decimal
from typing import List, TYPE_CHECKING

from sqlalchemy import String, DateTime, Enum, ForeignKey, Text, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.group import Group


class SplitType(str, enum.Enum):
    """Type of expense split."""
    EQUAL = "equal"
    EXACT = "exact"
    PERCENTAGE = "percentage"


class Expense(Base):
    """
    Expense model representing a shared expense.
    
    Attributes:
        id: Unique identifier (UUID)
        group_id: Optional group ID (nullable for non-group expenses)
        description: Expense description
        amount: Total expense amount
        currency: Currency code (default: INR)
        paid_by_id: User who paid the expense
        split_type: How the expense is split
        created_by_id: User who created the expense record
    """
    __tablename__ = "expenses"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        nullable=False
    )
    paid_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    split_type: Mapped[SplitType] = mapped_column(
        Enum(SplitType),
        default=SplitType.EQUAL,
        nullable=False
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    group: Mapped["Group | None"] = relationship(
        "Group",
        back_populates="expenses"
    )
    paid_by: Mapped["User"] = relationship(
        "User",
        foreign_keys=[paid_by_id],
        back_populates="expenses_paid"
    )
    created_by: Mapped["User"] = relationship(
        "User",
        foreign_keys=[created_by_id],
        back_populates="expenses_created"
    )
    splits: Mapped[List["ExpenseSplit"]] = relationship(
        "ExpenseSplit",
        back_populates="expense",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Expense(id={self.id}, description={self.description}, amount={self.amount})>"


class ExpenseSplit(Base):
    """
    ExpenseSplit model representing how an expense is divided among users.
    
    Attributes:
        id: Unique identifier (UUID)
        expense_id: ID of the parent expense
        user_id: User who owes this split
        owed_amount: Amount owed by this user
        paid_amount: Amount this user contributed (if multiple payers)
    """
    __tablename__ = "expense_splits"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    expense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expenses.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    owed_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )
    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False
    )
    
    # Relationships
    expense: Mapped["Expense"] = relationship(
        "Expense",
        back_populates="splits"
    )
    user: Mapped["User"] = relationship(
        "User",
        back_populates="expense_splits"
    )
    
    def __repr__(self) -> str:
        return f"<ExpenseSplit(expense={self.expense_id}, user={self.user_id}, owed={self.owed_amount})>"
