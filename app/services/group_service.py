"""
Group service for group and membership operations.
"""

from typing import List, Optional
import uuid

from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.group import Group, GroupMember, GroupRole
from app.models.user import User
from app.schemas.group import GroupCreate, GroupUpdate


class GroupService:
    """
    Service class for group-related operations.
    Follows Single Responsibility Principle - handles only group logic.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(
        self,
        group_data: GroupCreate,
        creator_id: uuid.UUID
    ) -> Group:
        """
        Create a new group with the creator as admin.
        
        Args:
            group_data: Group creation data
            creator_id: User creating the group
            
        Returns:
            Created Group instance
        """
        group = Group(
            name=group_data.name,
            description=group_data.description,
            icon=group_data.icon,
            created_by_id=creator_id
        )
        
        self.db.add(group)
        self.db.flush()  # Get group ID
        
        # Add creator as admin
        creator_member = GroupMember(
            group_id=group.id,
            user_id=creator_id,
            role=GroupRole.ADMIN
        )
        self.db.add(creator_member)
        
        # Add initial members if provided
        if group_data.member_ids:
            for member_id in group_data.member_ids:
                if member_id != creator_id:
                    member = GroupMember(
                        group_id=group.id,
                        user_id=member_id,
                        role=GroupRole.MEMBER
                    )
                    self.db.add(member)
        
        self.db.commit()
        self.db.refresh(group)
        
        return group
    
    def get_by_id(
        self,
        group_id: uuid.UUID,
        include_members: bool = False
    ) -> Optional[Group]:
        """Get group by ID."""
        query = self.db.query(Group).filter(Group.id == group_id)
        
        if include_members:
            query = query.options(
                joinedload(Group.members).joinedload(GroupMember.user)
            )
        
        return query.first()
    
    def get_user_groups(self, user_id: uuid.UUID) -> List[Group]:
        """
        Get all groups where user is a member.
        
        Args:
            user_id: User ID
            
        Returns:
            List of Group instances
        """
        return self.db.query(Group).join(
            GroupMember,
            GroupMember.group_id == Group.id
        ).filter(
            GroupMember.user_id == user_id
        ).all()
    
    def update(
        self,
        group_id: uuid.UUID,
        update_data: GroupUpdate,
        user_id: uuid.UUID
    ) -> Group:
        """
        Update a group.
        
        Args:
            group_id: Group ID
            update_data: Fields to update
            user_id: User making the update
            
        Returns:
            Updated Group instance
        """
        group = self.get_by_id(group_id)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
        
        # Check if user is admin
        if not self._is_admin(group_id, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can update the group"
            )
        
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(group, field, value)
        
        self.db.commit()
        self.db.refresh(group)
        
        return group
    
    def delete(self, group_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """
        Delete a group.
        
        Args:
            group_id: Group ID
            user_id: User making the deletion
        """
        group = self.get_by_id(group_id)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
        
        # Check if user is admin
        if not self._is_admin(group_id, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can delete the group"
            )
        
        self.db.delete(group)
        self.db.commit()
    
    # ==================== Membership Operations ====================
    
    def add_members(
        self,
        group_id: uuid.UUID,
        user_ids: List[uuid.UUID],
        added_by: uuid.UUID
    ) -> List[GroupMember]:
        """
        Add members to a group.
        
        Args:
            group_id: Group ID
            user_ids: User IDs to add
            added_by: User adding members
            
        Returns:
            List of created GroupMember instances
        """
        group = self.get_by_id(group_id)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
        
        # Check if user is member
        if not self._is_member(group_id, added_by):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only group members can add new members"
            )
        
        # Get existing member IDs
        existing_ids = {
            m.user_id for m in
            self.db.query(GroupMember).filter(
                GroupMember.group_id == group_id
            ).all()
        }
        
        new_members = []
        for user_id in user_ids:
            if user_id not in existing_ids:
                # Verify user exists
                user = self.db.query(User).filter(User.id == user_id).first()
                if user:
                    member = GroupMember(
                        group_id=group_id,
                        user_id=user_id,
                        role=GroupRole.MEMBER
                    )
                    self.db.add(member)
                    new_members.append(member)
        
        self.db.commit()
        for member in new_members:
            self.db.refresh(member)
        
        return new_members
    
    def remove_member(
        self,
        group_id: uuid.UUID,
        user_id: uuid.UUID,
        removed_by: uuid.UUID
    ) -> None:
        """
        Remove a member from a group.
        
        Args:
            group_id: Group ID
            user_id: User ID to remove
            removed_by: User removing the member
        """
        group = self.get_by_id(group_id)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found"
            )
        
        # User can remove themselves, or admin can remove anyone
        if removed_by != user_id and not self._is_admin(group_id, removed_by):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can remove other members"
            )
        
        membership = self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()
        
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found in group"
            )
        
        self.db.delete(membership)
        self.db.commit()
    
    def get_members(self, group_id: uuid.UUID) -> List[GroupMember]:
        """Get all members of a group."""
        return self.db.query(GroupMember).options(
            joinedload(GroupMember.user)
        ).filter(
            GroupMember.group_id == group_id
        ).all()
    
    # ==================== Helper Methods ====================
    
    def _is_member(self, group_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Check if user is a member of the group."""
        return self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first() is not None
    
    def _is_admin(self, group_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Check if user is an admin of the group."""
        member = self.db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.role == GroupRole.ADMIN
        ).first()
        return member is not None
