"""
Settlement model for tracking payments between users.
"""

import uuid
import enum
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import String, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.group import Group


class PaymentMethod(str, enum.Enum):
    """Method of payment for settlement."""
    CASH = "cash"
    UPI = "upi"
    BANK_TRANSFER = "bank_transfer"
    RAZORPAY = "razorpay"
    PHONEPE = "phonepe"


class SettlementStatus(str, enum.Enum):
    """Status of a settlement payment."""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class Settlement(Base):
    """
    Settlement model representing a payment from one user to another.
    
    Attributes:
        id: Unique identifier (UUID)
        payer_id: User making the payment
        payee_id: User receiving the payment
        group_id: Optional group context
        amount: Settlement amount
        payment_method: How the payment was made
        payment_reference: External payment reference (transaction ID)
        status: Payment status
    """
    __tablename__ = "settlements"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    payer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    payee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="SET NULL"),
        nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )
    payment_method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod),
        default=PaymentMethod.CASH,
        nullable=False
    )
    payment_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )
    status: Mapped[SettlementStatus] = mapped_column(
        Enum(SettlementStatus),
        default=SettlementStatus.PENDING,
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    payer: Mapped["User"] = relationship(
        "User",
        foreign_keys=[payer_id],
        back_populates="settlements_as_payer"
    )
    payee: Mapped["User"] = relationship(
        "User",
        foreign_keys=[payee_id],
        back_populates="settlements_as_payee"
    )
    group: Mapped["Group | None"] = relationship(
        "Group",
        back_populates="settlements"
    )
    
    def __repr__(self) -> str:
        return f"<Settlement(payer={self.payer_id}, payee={self.payee_id}, amount={self.amount})>"
