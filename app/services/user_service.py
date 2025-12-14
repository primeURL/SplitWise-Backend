"""
User service for user management and friendship operations.
"""

from typing import List, Optional
import uuid

from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from fastapi import HTTPException, status

from app.models.user import User, Friendship, FriendshipStatus
from app.schemas.user import UserUpdate, FriendshipUpdate


class UserService:
    """
    Service class for user-related operations.
    Follows Single Responsibility Principle - handles only user logic.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.db.query(User).filter(User.email == email).first()
    
    def update_profile(
        self,
        user_id: uuid.UUID,
        update_data: UserUpdate
    ) -> User:
        """
        Update user profile.
        
        Args:
            user_id: User ID
            update_data: Fields to update
            
        Returns:
            Updated User instance
        """
        user = self.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(user, field, value)
        
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def search_users(
        self,
        query: str,
        current_user_id: uuid.UUID,
        limit: int = 20
    ) -> List[User]:
        """
        Search users by name or email.
        
        Args:
            query: Search query
            current_user_id: Current user ID (excluded from results)
            limit: Maximum results
            
        Returns:
            List of matching users
        """
        search_pattern = f"%{query}%"
        
        return self.db.query(User).filter(
            User.id != current_user_id,
            or_(
                User.name.ilike(search_pattern),
                User.email.ilike(search_pattern)
            )
        ).limit(limit).all()
    
    # ==================== Friendship Operations ====================
    
    def send_friend_request(
        self,
        user_id: uuid.UUID,
        friend_id: uuid.UUID
    ) -> Friendship:
        """
        Send a friend request.
        
        Args:
            user_id: Sender user ID
            friend_id: Recipient user ID
            
        Returns:
            Created Friendship instance
        """
        if user_id == friend_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot send friend request to yourself"
            )
        
        # Check if friend exists
        friend = self.get_by_id(friend_id)
        if not friend:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check for existing friendship
        existing = self.db.query(Friendship).filter(
            or_(
                and_(
                    Friendship.user_id == user_id,
                    Friendship.friend_id == friend_id
                ),
                and_(
                    Friendship.user_id == friend_id,
                    Friendship.friend_id == user_id
                )
            )
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Friendship already exists or pending"
            )
        
        friendship = Friendship(
            user_id=user_id,
            friend_id=friend_id,
            status=FriendshipStatus.PENDING
        )
        
        self.db.add(friendship)
        self.db.commit()
        self.db.refresh(friendship)
        
        return friendship
    
    def update_friend_request(
        self,
        user_id: uuid.UUID,
        friend_id: uuid.UUID,
        update_data: FriendshipUpdate
    ) -> Friendship:
        """
        Accept or reject a friend request.
        
        Args:
            user_id: Current user (recipient of request)
            friend_id: User who sent the request
            update_data: New status
            
        Returns:
            Updated Friendship instance
        """
        friendship = self.db.query(Friendship).filter(
            Friendship.user_id == friend_id,
            Friendship.friend_id == user_id,
            Friendship.status == FriendshipStatus.PENDING
        ).first()
        
        if not friendship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Friend request not found"
            )
        
        friendship.status = update_data.status
        self.db.commit()
        self.db.refresh(friendship)
        
        return friendship
    
    def remove_friend(
        self,
        user_id: uuid.UUID,
        friend_id: uuid.UUID
    ) -> None:
        """
        Remove a friend.
        
        Args:
            user_id: Current user ID
            friend_id: Friend to remove
        """
        friendship = self.db.query(Friendship).filter(
            or_(
                and_(
                    Friendship.user_id == user_id,
                    Friendship.friend_id == friend_id
                ),
                and_(
                    Friendship.user_id == friend_id,
                    Friendship.friend_id == user_id
                )
            )
        ).first()
        
        if not friendship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Friendship not found"
            )
        
        self.db.delete(friendship)
        self.db.commit()
    
    def get_friends(self, user_id: uuid.UUID) -> List[User]:
        """
        Get list of friends (accepted friendships).
        
        Args:
            user_id: User ID
            
        Returns:
            List of friend User instances
        """
        # Friends where user initiated
        initiated = self.db.query(User).join(
            Friendship,
            and_(
                Friendship.friend_id == User.id,
                Friendship.user_id == user_id,
                Friendship.status == FriendshipStatus.ACCEPTED
            )
        ).all()
        
        # Friends where user was recipient
        received = self.db.query(User).join(
            Friendship,
            and_(
                Friendship.user_id == User.id,
                Friendship.friend_id == user_id,
                Friendship.status == FriendshipStatus.ACCEPTED
            )
        ).all()
        
        return list(set(initiated + received))
    
    def get_pending_requests(self, user_id: uuid.UUID) -> List[Friendship]:
        """
        Get pending friend requests received by user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of pending Friendship instances
        """
        return self.db.query(Friendship).filter(
            Friendship.friend_id == user_id,
            Friendship.status == FriendshipStatus.PENDING
        ).all()
