"""
User and Friendship models for user management and social connections.
"""

import uuid
import enum
from datetime import datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import String, DateTime, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

if TYPE_CHECKING:
    from app.models.group import GroupMember
    from app.models.expense import Expense, ExpenseSplit
    from app.models.settlement import Settlement


class FriendshipStatus(str, enum.Enum):
    """Status of a friendship request."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class User(Base):
    """
    User model representing application users.
    
    Attributes:
        id: Unique identifier (UUID)
        email: User email (unique)
        password_hash: Hashed password
        name: Display name
        phone: Optional phone number
        avatar_url: Optional profile picture URL
    """
    __tablename__ = "users"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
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
    group_memberships: Mapped[List["GroupMember"]] = relationship(
        "GroupMember",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    expenses_paid: Mapped[List["Expense"]] = relationship(
        "Expense",
        foreign_keys="Expense.paid_by_id",
        back_populates="paid_by"
    )
    expenses_created: Mapped[List["Expense"]] = relationship(
        "Expense",
        foreign_keys="Expense.created_by_id",
        back_populates="created_by"
    )
    expense_splits: Mapped[List["ExpenseSplit"]] = relationship(
        "ExpenseSplit",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    # Friendship relationships
    friendships_initiated: Mapped[List["Friendship"]] = relationship(
        "Friendship",
        foreign_keys="Friendship.user_id",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    friendships_received: Mapped[List["Friendship"]] = relationship(
        "Friendship",
        foreign_keys="Friendship.friend_id",
        back_populates="friend",
        cascade="all, delete-orphan"
    )
    
    # Settlements
    settlements_as_payer: Mapped[List["Settlement"]] = relationship(
        "Settlement",
        foreign_keys="Settlement.payer_id",
        back_populates="payer"
    )
    settlements_as_payee: Mapped[List["Settlement"]] = relationship(
        "Settlement",
        foreign_keys="Settlement.payee_id",
        back_populates="payee"
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, name={self.name})>"


class Friendship(Base):
    """
    Friendship model for managing user connections.
    Represents a directional friendship request from user to friend.
    """
    __tablename__ = "friendships"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    friend_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    status: Mapped[FriendshipStatus] = mapped_column(
        Enum(FriendshipStatus),
        default=FriendshipStatus.PENDING,
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="friendships_initiated"
    )
    friend: Mapped["User"] = relationship(
        "User",
        foreign_keys=[friend_id],
        back_populates="friendships_received"
    )
    
    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="unique_friendship"),
    )
    
    def __repr__(self) -> str:
        return f"<Friendship(user={self.user_id}, friend={self.friend_id}, status={self.status})>"
