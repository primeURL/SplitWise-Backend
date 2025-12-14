"""
Splitwise Clone Backend - Main Application Entry Point.

A comprehensive expense-sharing application built with FastAPI.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, Base
from app.routes import (
    auth_router,
    users_router,
    groups_router,
    expenses_router,
    settlements_router,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup: Create database tables
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created")
    yield
    # Shutdown: Cleanup (if needed)
    print("👋 Application shutting down")


# Create FastAPI application
app = FastAPI(
    title="Splitwise Clone API",
    description="""
    ## Splitwise Clone Backend API
    
    A comprehensive expense-sharing application with the following features:
    
    ### Features
    - **Authentication**: JWT-based authentication with access and refresh tokens
    - **User Management**: Profile management and friend connections
    - **Groups**: Create and manage expense groups
    - **Expenses**: Track shared expenses with flexible splitting options
    - **Settlements**: Calculate balances and record settlements
    
    ### Split Types
    - **Equal**: Split equally among all participants
    - **Exact**: Specify exact amounts for each participant
    - **Percentage**: Split by percentage
    
    ### Settlement Algorithm
    Uses simplified debt algorithm to minimize the number of transactions needed.
    """,
    version="1.0.0",
    contact={
        "name": "Splitwise Clone",
        "email": "support@splitwiseclone.com",
    },
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(users_router, prefix=settings.api_v1_prefix)
app.include_router(groups_router, prefix=settings.api_v1_prefix)
app.include_router(expenses_router, prefix=settings.api_v1_prefix)
app.include_router(settlements_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint for health check."""
    return {
        "status": "healthy",
        "message": "Splitwise Clone API is running",
        "version": "1.0.0"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
