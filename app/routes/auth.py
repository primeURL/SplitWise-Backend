"""
Authentication routes for registration, login, and token refresh.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserLogin, Token, UserResponse
from app.utils.error_handler import common_error_handler

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Register a new user.
    
    - **email**: Valid email address (must be unique)
    - **password**: Password (min 6 characters)
    - **name**: Display name
    - **phone**: Optional phone number
    """
    try:
        auth_service = AuthService(db)
        user = auth_service.register(user_data)
        return user
    except Exception as e:
        common_error_handler(e, "Registration")


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: Session = Depends(get_db)
):
    """
    Login with email and password.
    
    Returns access and refresh tokens.
    """
    try:
        auth_service = AuthService(db)
        return auth_service.login(credentials)
    except Exception as e:
        common_error_handler(e, "Login")


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """
    Refresh access token using a valid refresh token.
    
    Returns new access and refresh tokens.
    """
    try:
        auth_service = AuthService(db)
        return auth_service.refresh_tokens(refresh_token)
    except Exception as e:
        common_error_handler(e, "Token refresh")
