"""
User and authentication related Pydantic schemas.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import FriendshipStatus


# ==================== Authentication Schemas ====================

class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)
    name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=10)


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """JWT token payload structure."""
    sub: str  # User ID
    exp: int  # Expiration timestamp
    type: str  # "access" or "refresh"


# ==================== User Schemas ====================

class UserUpdate(BaseModel):
    """Schema for updating user profile."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = Field(None, max_length=500)


class UserResponse(BaseModel):
    """Schema for user response data."""
    id: uuid.UUID
    email: str
    name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserSearchResponse(BaseModel):
    """Schema for user search results."""
    id: uuid.UUID
    email: str
    name: str
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


# ==================== Friendship Schemas ====================

class FriendshipCreate(BaseModel):
    """Schema for sending a friend request."""
    friend_id: uuid.UUID


class FriendshipUpdate(BaseModel):
    """Schema for accepting/rejecting a friend request."""
    status: FriendshipStatus


class FriendshipResponse(BaseModel):
    """Schema for friendship response data."""
    id: uuid.UUID
    user: UserSearchResponse
    friend: UserSearchResponse
    status: FriendshipStatus
    created_at: datetime

    class Config:
        from_attributes = True


class FriendResponse(BaseModel):
    """Simplified friend response for friend list."""
    id: uuid.UUID
    email: str
    name: str
    avatar_url: Optional[str] = None
    friendship_status: FriendshipStatus

    class Config:
        from_attributes = True
