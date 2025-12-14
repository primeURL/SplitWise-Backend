"""Routes package initialization."""

from app.routes.auth import router as auth_router
from app.routes.users import router as users_router
from app.routes.groups import router as groups_router
from app.routes.expenses import router as expenses_router
from app.routes.settlements import router as settlements_router

__all__ = [
    "auth_router",
    "users_router",
    "groups_router",
    "expenses_router",
    "settlements_router",
]
