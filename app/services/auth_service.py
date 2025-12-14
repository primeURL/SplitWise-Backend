"""
Authentication service for user registration and login.
"""

from typing import Optional
import uuid

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, Token
from app.utils.auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)


class AuthService:
    """
    Service class for authentication operations.
    Follows Single Responsibility Principle - handles only auth logic.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def register(self, user_data: UserCreate) -> User:
        """
        Register a new user.
        
        Args:
            user_data: User registration data
            
        Returns:
            Created User instance
            
        Raises:
            HTTPException: If email already exists
        """
        # Check if email exists
        existing_user = self.db.query(User).filter(
            User.email == user_data.email
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create user
        user = User(
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            # password_hash=user_data.password,
            name=user_data.name,
            phone=user_data.phone
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def login(self, credentials: UserLogin) -> Token:
        """
        Authenticate user and return tokens.
        
        Args:
            credentials: User login credentials
            
        Returns:
            Token with access and refresh tokens
            
        Raises:
            HTTPException: If credentials are invalid
        """
        user = self.db.query(User).filter(
            User.email == credentials.email
        ).first()
        
        if not user or not verify_password(credentials.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        access_token = create_access_token(str(user.id))
        refresh_token = create_refresh_token(str(user.id))
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token
        )
    
    def refresh_tokens(self, refresh_token: str) -> Token:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New Token with access and refresh tokens
            
        Raises:
            HTTPException: If refresh token is invalid
        """
        payload = decode_token(refresh_token)
        
        if not payload or payload.type != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Verify user still exists
        user = self.db.query(User).filter(
            User.id == uuid.UUID(payload.sub)
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        new_access_token = create_access_token(str(user.id))
        new_refresh_token = create_refresh_token(str(user.id))
        
        return Token(
            access_token=new_access_token,
            refresh_token=new_refresh_token
        )
    
    def get_current_user(self, token: str) -> Optional[User]:
        """
        Get current user from access token.
        
        Args:
            token: JWT access token
            
        Returns:
            User if valid, None otherwise
        """
        payload = decode_token(token)
        
        if not payload or payload.type != "access":
            return None
        
        user = self.db.query(User).filter(
            User.id == uuid.UUID(payload.sub)
        ).first()
        
        return user
