"""
Group related Pydantic schemas.
"""

import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field

from app.models.group import GroupRole
from app.schemas.user import UserSearchResponse


# ==================== Group Schemas ====================

class GroupCreate(BaseModel):
    """Schema for creating a new group."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    icon: Optional[str] = Field(None, max_length=10)  # Emoji
    member_ids: Optional[List[uuid.UUID]] = Field(default_factory=list)


class GroupUpdate(BaseModel):
    """Schema for updating a group."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    icon: Optional[str] = Field(None, max_length=10)


class GroupResponse(BaseModel):
    """Schema for group response data."""
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    created_at: datetime
    member_count: int = 0

    class Config:
        from_attributes = True


# ==================== Group Member Schemas ====================

class GroupMemberAdd(BaseModel):
    """Schema for adding members to a group."""
    user_ids: List[uuid.UUID]


class GroupMemberResponse(BaseModel):
    """Schema for group member response data."""
    id: uuid.UUID
    user: UserSearchResponse
    role: GroupRole
    joined_at: datetime

    class Config:
        from_attributes = True


class GroupDetailResponse(BaseModel):
    """Schema for detailed group response with members."""
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    created_by: Optional[UserSearchResponse] = None
    members: List[GroupMemberResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
