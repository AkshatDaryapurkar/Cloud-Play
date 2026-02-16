"""
Cloud Gaming Platform - Routes Package
"""

from backend.api.routes.auth import router as auth_router
from backend.api.routes.games import router as games_router
from backend.api.routes.sessions import router as sessions_router
from backend.api.routes.admin import router as admin_router
from backend.api.routes.invites import router as invites_router

__all__ = ["auth_router", "games_router", "sessions_router", "admin_router"]
