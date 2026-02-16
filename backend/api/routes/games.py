"""
Cloud Gaming Platform - Game Library Routes
Game browsing, details, and availability endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional

from backend.database.db import get_db
from backend.api.models.game import Game
from backend.api.models.session import Session, SessionStatus
from backend.utils.logger import api_logger

router = APIRouter(prefix="/games", tags=["Games"])


# --- Response Schemas ---

class GameResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str]
    cover_image: Optional[str]
    banner_image: Optional[str]
    genre: Optional[str]
    publisher: Optional[str]
    release_year: Optional[int]
    required_ram_mb: int
    required_vcpus: int
    required_gpu: bool
    is_active: bool
    available_vms: int = 0
    queue_length: int = 0
    avg_wait_minutes: int = 0
    total_sessions: int = 0
    popularity_score: float = 0.0


class GameListResponse(BaseModel):
    games: List[GameResponse]
    total: int
    page: int
    per_page: int


# --- Routes ---

@router.get("", response_model=GameListResponse)
async def list_games(
    page: int = Query(1, ge=1),
    per_page: int = Query(12, ge=1, le=50),
    genre: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = Query("popularity", regex="^(name|popularity|release_year)$"),
    db: AsyncSession = Depends(get_db),
):
    """
    List available games with availability info.
    
    Supports filtering by genre, text search, and sorting.
    """
    query = select(Game).where(Game.is_active == True)

    if genre:
        query = query.where(Game.genre == genre)

    if search:
        query = query.where(Game.name.ilike(f"%{search}%"))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Sort
    if sort_by == "name":
        query = query.order_by(Game.name)
    elif sort_by == "release_year":
        query = query.order_by(Game.release_year.desc())
    else:
        query = query.order_by(Game.popularity_score.desc())

    # Paginate
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    result = await db.execute(query)
    games = result.scalars().all()

    # Enrich with availability data
    game_responses = []
    for game in games:
        # Count active sessions for this game
        active_result = await db.execute(
            select(func.count())
            .select_from(Session)
            .where(Session.game_id == game.id, Session.status == SessionStatus.STREAMING)
        )
        active_count = active_result.scalar() or 0

        # Count queued users
        queued_result = await db.execute(
            select(func.count())
            .select_from(Session)
            .where(Session.game_id == game.id, Session.status == SessionStatus.QUEUED)
        )
        queue_length = queued_result.scalar() or 0

        available = max(0, game.max_concurrent_sessions - active_count)

        game_responses.append(
            GameResponse(
                id=game.id,
                name=game.name,
                slug=game.slug,
                description=game.description,
                cover_image=game.cover_image,
                banner_image=game.banner_image,
                genre=game.genre,
                publisher=game.publisher,
                release_year=game.release_year,
                required_ram_mb=game.required_ram_mb,
                required_vcpus=game.required_vcpus,
                required_gpu=game.required_gpu,
                is_active=game.is_active,
                available_vms=available,
                queue_length=queue_length,
                avg_wait_minutes=queue_length * 2 if queue_length > 0 else 0,
                total_sessions=game.total_sessions,
                popularity_score=game.popularity_score,
            )
        )

    return GameListResponse(
        games=game_responses,
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/genres")
async def list_genres(db: AsyncSession = Depends(get_db)):
    """Get list of available game genres."""
    result = await db.execute(
        select(Game.genre).where(Game.is_active == True).distinct()
    )
    genres = [row[0] for row in result.all() if row[0]]
    return {"genres": sorted(genres)}


@router.get("/{game_id}", response_model=GameResponse)
async def get_game(game_id: str, db: AsyncSession = Depends(get_db)):
    """Get detailed info about a specific game."""
    result = await db.execute(select(Game).where(Game.id == game_id))
    game = result.scalar_one_or_none()

    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    # Get availability
    active_result = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(Session.game_id == game.id, Session.status == SessionStatus.STREAMING)
    )
    active_count = active_result.scalar() or 0

    queued_result = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(Session.game_id == game.id, Session.status == SessionStatus.QUEUED)
    )
    queue_length = queued_result.scalar() or 0

    return GameResponse(
        id=game.id,
        name=game.name,
        slug=game.slug,
        description=game.description,
        cover_image=game.cover_image,
        banner_image=game.banner_image,
        genre=game.genre,
        publisher=game.publisher,
        release_year=game.release_year,
        required_ram_mb=game.required_ram_mb,
        required_vcpus=game.required_vcpus,
        required_gpu=game.required_gpu,
        is_active=game.is_active,
        available_vms=max(0, game.max_concurrent_sessions - active_count),
        queue_length=queue_length,
        avg_wait_minutes=queue_length * 2,
        total_sessions=game.total_sessions,
        popularity_score=game.popularity_score,
    )
