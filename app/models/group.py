"""
Group and GroupMember models for expense group management.
"""

import uuid
import enum
from datetime import datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import String, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.expense import Expense
    from app.models.settlement import Settlement


class GroupRole(str, enum.Enum):
    """Role of a member in a group."""
    ADMIN = "admin"
    MEMBER = "member"


class Group(Base):
    """
    Group model for organizing expenses among users.
    
    Attributes:
        id: Unique identifier (UUID)
        name: Group name
        description: Optional group description
        icon: Optional icon/emoji
        created_by_id: ID of the user who created the group
    """
    __tablename__ = "groups"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(10), nullable=True)  # Emoji
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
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
    created_by: Mapped["User"] = relationship(
        "User",
        foreign_keys=[created_by_id]
    )
    members: Mapped[List["GroupMember"]] = relationship(
        "GroupMember",
        back_populates="group",
        cascade="all, delete-orphan"
    )
    expenses: Mapped[List["Expense"]] = relationship(
        "Expense",
        back_populates="group",
        cascade="all, delete-orphan"
    )
    settlements: Mapped[List["Settlement"]] = relationship(
        "Settlement",
        back_populates="group"
    )
    
    def __repr__(self) -> str:
        return f"<Group(id={self.id}, name={self.name})>"


class GroupMember(Base):
    """
    GroupMember model representing the many-to-many relationship
    between users and groups with additional role information.
    """
    __tablename__ = "group_members"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    role: Mapped[GroupRole] = mapped_column(
        Enum(GroupRole),
        default=GroupRole.MEMBER,
        nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    group: Mapped["Group"] = relationship(
        "Group",
        back_populates="members"
    )
    user: Mapped["User"] = relationship(
        "User",
        back_populates="group_memberships"
    )
    
    def __repr__(self) -> str:
        return f"<GroupMember(group={self.group_id}, user={self.user_id}, role={self.role})>"
