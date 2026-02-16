"""
Cloud Gaming Platform - Admin Routes
VM management, platform statistics, and game CRUD for administrators.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List

from backend.database.db import get_db
from backend.api.models.user import User
from backend.api.models.game import Game
from backend.api.models.vm import VM
from backend.api.models.session import Session, SessionStatus
from backend.api.middleware.auth_middleware import get_admin_user
from backend.utils.helpers import generate_id, utc_now
from backend.utils.logger import api_logger

router = APIRouter(prefix="/admin", tags=["Admin"])


# --- Schemas ---

class CreateGameRequest(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    cover_image: Optional[str] = None
    banner_image: Optional[str] = None
    genre: Optional[str] = None
    publisher: Optional[str] = None
    release_year: Optional[int] = None
    template_name: str
    required_ram_mb: int = 2048
    required_vcpus: int = 2
    required_disk_gb: int = 20
    required_gpu: bool = False
    max_concurrent_sessions: int = 5


class PlatformStatsResponse(BaseModel):
    total_users: int
    active_sessions: int
    queued_users: int
    total_vms: int
    total_games: int
    total_sessions_all_time: int
    avg_session_minutes: float
    popular_games: List[dict]
    resource_usage: dict


# --- Routes ---

@router.get("/stats", response_model=PlatformStatsResponse)
async def get_platform_stats(
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive platform statistics."""
    # Total users
    user_count = await db.execute(select(func.count()).select_from(User))
    total_users = user_count.scalar() or 0

    # Active sessions
    active = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(Session.status == SessionStatus.STREAMING)
    )
    active_sessions = active.scalar() or 0

    # Queued users
    queued = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(Session.status == SessionStatus.QUEUED)
    )
    queued_users = queued.scalar() or 0

    # Total VMs
    vm_count = await db.execute(select(func.count()).select_from(VM))
    total_vms = vm_count.scalar() or 0

    # Total games
    game_count = await db.execute(select(func.count()).select_from(Game))
    total_games = game_count.scalar() or 0

    # All-time sessions
    all_sessions = await db.execute(select(func.count()).select_from(Session))
    total_sessions_all_time = all_sessions.scalar() or 0

    # Average session duration
    avg_dur = await db.execute(
        select(func.avg(Session.duration_minutes))
        .where(Session.status == SessionStatus.ENDED)
    )
    avg_session_minutes = round(avg_dur.scalar() or 0, 1)

    # Popular games (top 5)
    popular = await db.execute(
        select(Game.name, Game.total_sessions, Game.popularity_score)
        .order_by(Game.popularity_score.desc())
        .limit(5)
    )
    popular_games = [
        {"name": row[0], "total_sessions": row[1], "score": row[2]}
        for row in popular.all()
    ]

    # Mock resource usage
    import random
    resource_usage = {
        "cpu_percent": round(random.uniform(20, 60), 1),
        "ram_percent": round(random.uniform(40, 75), 1),
        "disk_percent": round(random.uniform(30, 60), 1),
        "network_mbps": round(random.uniform(50, 200), 1),
    }

    return PlatformStatsResponse(
        total_users=total_users,
        active_sessions=active_sessions,
        queued_users=queued_users,
        total_vms=total_vms,
        total_games=total_games,
        total_sessions_all_time=total_sessions_all_time,
        avg_session_minutes=avg_session_minutes,
        popular_games=popular_games,
        resource_usage=resource_usage,
    )


@router.post("/games")
async def create_game(
    request: CreateGameRequest,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a new game to the platform."""
    # Check slug uniqueness
    existing = await db.execute(select(Game).where(Game.slug == request.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Game slug already exists")

    game = Game(
        id=generate_id(),
        name=request.name,
        slug=request.slug,
        description=request.description,
        cover_image=request.cover_image,
        banner_image=request.banner_image,
        genre=request.genre,
        publisher=request.publisher,
        release_year=request.release_year,
        template_name=request.template_name,
        required_ram_mb=request.required_ram_mb,
        required_vcpus=request.required_vcpus,
        required_disk_gb=request.required_disk_gb,
        required_gpu=request.required_gpu,
        max_concurrent_sessions=request.max_concurrent_sessions,
    )
    db.add(game)
    await db.flush()

    api_logger.info(f"Game created: {game.name} ({game.id})")
    return {"id": game.id, "message": f"Game '{game.name}' created"}


@router.delete("/games/{game_id}")
async def delete_game(
    game_id: str,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a game from the platform."""
    result = await db.execute(select(Game).where(Game.id == game_id))
    game = result.scalar_one_or_none()

    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    # Check for active sessions
    active = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(
            Session.game_id == game_id,
            Session.status.in_([SessionStatus.STREAMING, SessionStatus.QUEUED]),
        )
    )
    if (active.scalar() or 0) > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete game with active sessions",
        )

    game.is_active = False
    await db.flush()

    api_logger.info(f"Game deactivated: {game.name}")
    return {"message": f"Game '{game.name}' deactivated"}


@router.get("/users")
async def list_users(
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """List all registered users."""
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).limit(100)
    )
    users = result.scalars().all()

    return {
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "is_active": u.is_active,
                "is_admin": u.is_admin,
                "total_playtime_minutes": u.total_playtime_minutes,
                "created_at": str(u.created_at),
            }
            for u in users
        ]
    }


@router.post("/users/{user_id}/toggle-admin")
async def toggle_admin(
    user_id: str,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle admin status for a user."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_admin = not user.is_admin
    await db.flush()

    return {"username": user.username, "is_admin": user.is_admin}


@router.post("/sessions/{session_id}/force-stop")
async def force_stop_session(
    session_id: str,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Force stop a gaming session (admin override)."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.status = SessionStatus.ENDED
    session.ended_at = utc_now()
    session.end_reason = "admin_force_stop"
    await db.flush()

    api_logger.info(f"Session {session_id} force-stopped by admin {admin.username}")
    return {"message": f"Session {session_id} force-stopped"}
