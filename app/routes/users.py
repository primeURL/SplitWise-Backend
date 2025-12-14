"""
User management routes.
"""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.user_service import UserService
from app.schemas.user import (
    UserResponse,
    UserUpdate,
    UserSearchResponse,
    FriendshipCreate,
    FriendshipUpdate,
    FriendshipResponse,
    FriendResponse,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user's profile."""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user's profile."""
    user_service = UserService(db)
    return user_service.update_profile(current_user.id, update_data)


@router.get("/search", response_model=List[UserSearchResponse])
async def search_users(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Search users by name or email.
    
    - **q**: Search query (searches name and email)
    - **limit**: Maximum results (default 20, max 50)
    """
    user_service = UserService(db)
    return user_service.search_users(q, current_user.id, limit)


# ==================== Friends Routes ====================

@router.get("/friends", response_model=List[UserSearchResponse])
async def get_friends(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of friends (accepted friendships)."""
    user_service = UserService(db)
    return user_service.get_friends(current_user.id)


@router.get("/friends/pending", response_model=List[FriendshipResponse])
async def get_pending_friend_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get pending friend requests."""
    user_service = UserService(db)
    return user_service.get_pending_requests(current_user.id)


@router.post("/friends/{user_id}", response_model=FriendshipResponse, status_code=201)
async def send_friend_request(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a friend request to another user."""
    import uuid
    user_service = UserService(db)
    return user_service.send_friend_request(
        current_user.id,
        uuid.UUID(user_id)
    )


@router.put("/friends/{user_id}", response_model=FriendshipResponse)
async def respond_to_friend_request(
    user_id: str,
    update_data: FriendshipUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accept or reject a friend request.
    
    - **status**: "accepted" or "rejected"
    """
    import uuid
    user_service = UserService(db)
    return user_service.update_friend_request(
        current_user.id,
        uuid.UUID(user_id),
        update_data
    )


@router.delete("/friends/{user_id}", status_code=204)
async def remove_friend(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a friend."""
    import uuid
    user_service = UserService(db)
    user_service.remove_friend(current_user.id, uuid.UUID(user_id))
    return None
