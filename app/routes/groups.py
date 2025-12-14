"""
Group management routes.
"""

from typing import List
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.group_service import GroupService
from app.schemas.group import (
    GroupCreate,
    GroupUpdate,
    GroupResponse,
    GroupDetailResponse,
    GroupMemberAdd,
    GroupMemberResponse,
)

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.post("/", response_model=GroupResponse, status_code=201)
async def create_group(
    group_data: GroupCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new group.
    
    The creator is automatically added as an admin.
    
    - **name**: Group name
    - **description**: Optional description
    - **icon**: Optional emoji icon
    - **member_ids**: Optional initial member IDs
    """
    group_service = GroupService(db)
    group = group_service.create(group_data, current_user.id)
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        icon=group.icon,
        created_at=group.created_at,
        member_count=len(group.members)
    )


@router.get("/", response_model=List[GroupResponse])
async def list_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all groups the current user is a member of."""
    group_service = GroupService(db)
    groups = group_service.get_user_groups(current_user.id)
    
    return [
        GroupResponse(
            id=g.id,
            name=g.name,
            description=g.description,
            icon=g.icon,
            created_at=g.created_at,
            member_count=len(g.members)
        )
        for g in groups
    ]


@router.get("/{group_id}", response_model=GroupDetailResponse)
async def get_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get group details including members."""
    from fastapi import HTTPException, status
    
    group_service = GroupService(db)
    group = group_service.get_by_id(uuid.UUID(group_id), include_members=True)
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    
    # Check if user is a member
    is_member = any(m.user_id == current_user.id for m in group.members)
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this group"
        )
    
    return group


@router.put("/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: str,
    update_data: GroupUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update a group (admin only).
    
    - **name**: New group name
    - **description**: New description
    - **icon**: New emoji icon
    """
    group_service = GroupService(db)
    group = group_service.update(
        uuid.UUID(group_id),
        update_data,
        current_user.id
    )
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        icon=group.icon,
        created_at=group.created_at,
        member_count=len(group.members)
    )


@router.delete("/{group_id}", status_code=204)
async def delete_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a group (admin only)."""
    group_service = GroupService(db)
    group_service.delete(uuid.UUID(group_id), current_user.id)
    return None


# ==================== Member Routes ====================

@router.post("/{group_id}/members", response_model=List[GroupMemberResponse], status_code=201)
async def add_members(
    group_id: str,
    member_data: GroupMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Add members to a group.
    
    Any group member can add new members.
    
    - **user_ids**: List of user IDs to add
    """
    group_service = GroupService(db)
    members = group_service.add_members(
        uuid.UUID(group_id),
        member_data.user_ids,
        current_user.id
    )
    return members


@router.get("/{group_id}/members", response_model=List[GroupMemberResponse])
async def list_members(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all members of a group."""
    from fastapi import HTTPException, status
    
    group_service = GroupService(db)
    
    # Verify membership
    if not group_service._is_member(uuid.UUID(group_id), current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this group"
        )
    
    return group_service.get_members(uuid.UUID(group_id))


@router.delete("/{group_id}/members/{user_id}", status_code=204)
async def remove_member(
    group_id: str,
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Remove a member from a group.
    
    Users can remove themselves, admins can remove anyone.
    """
    group_service = GroupService(db)
    group_service.remove_member(
        uuid.UUID(group_id),
        uuid.UUID(user_id),
        current_user.id
    )
    return None
