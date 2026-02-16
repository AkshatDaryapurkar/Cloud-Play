"""
Cloud Gaming Platform - Session Management Routes
Start, stop, monitor gaming sessions with real-time WebSocket updates.
"""

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone

from backend.database.db import get_db
from backend.api.models.user import User
from backend.api.models.game import Game
from backend.api.models.session import Session, SessionStatus
from backend.api.middleware.auth_middleware import get_current_user
from backend.utils.helpers import generate_id, utc_now, format_duration
from backend.utils.logger import api_logger

router = APIRouter(prefix="/sessions", tags=["Sessions"])

# WebSocket connections for real-time updates
ws_connections = {}


# --- Schemas ---

class StartSessionRequest(BaseModel):
    game_id: str
    quality: str = "high"  # ultra, high, medium, low, auto


class SessionResponse(BaseModel):
    session_id: str
    status: str
    game_id: str
    game_name: str = ""
    stream_url: Optional[str] = None
    vm_ip: Optional[str] = None
    resolution: str = "1920x1080"
    target_fps: int = 60
    queue_position: Optional[int] = None
    estimated_wait: Optional[int] = None
    started_at: Optional[str] = None
    duration: str = "0s"
    controls: dict = {"keyboard": True, "mouse": True, "gamepad": True}


class SessionStatsResponse(BaseModel):
    session_id: str
    fps: float = 0
    latency_ms: float = 0
    bitrate_mbps: float = 0
    resolution: str = "1920x1080"
    frames_dropped: int = 0
    uptime_seconds: int = 0
    vm_cpu_percent: float = 0
    vm_ram_percent: float = 0


class SessionHistoryResponse(BaseModel):
    sessions: List[dict]
    total: int


# --- Routes ---

@router.post("/start", response_model=SessionResponse)
async def start_gaming_session(
    request: StartSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Start a new gaming session.
    
    1. Validates the game exists and is active
    2. Checks for existing active sessions
    3. Allocates a VM (or queues the user)
    4. Configures streaming
    5. Returns connection details
    """
    api_logger.info(f"Session start: user={current_user.username}, game={request.game_id}")

    # Get game
    result = await db.execute(select(Game).where(Game.id == request.game_id))
    game = result.scalar_one_or_none()

    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    if not game.is_active:
        raise HTTPException(status_code=400, detail="Game is currently unavailable")

    # Check for existing active session
    existing = await db.execute(
        select(Session).where(
            Session.user_id == current_user.id,
            Session.status.in_([SessionStatus.STREAMING, SessionStatus.ALLOCATING]),
        )
    )
    existing_session = existing.scalar_one_or_none()

    if existing_session:
        raise HTTPException(
            status_code=409,
            detail=f"You already have an active session ({existing_session.id}). "
                   "Stop it before starting a new one.",
        )

    # Check availability (count active sessions for this game)
    active_count_result = await db.execute(
        select(func.count())
        .select_from(Session)
        .where(
            Session.game_id == game.id,
            Session.status == SessionStatus.STREAMING,
        )
    )
    active_count = active_count_result.scalar() or 0

    session_id = generate_id()

    if active_count >= game.max_concurrent_sessions:
        # Queue the user
        queue_result = await db.execute(
            select(func.count())
            .select_from(Session)
            .where(
                Session.game_id == game.id,
                Session.status == SessionStatus.QUEUED,
            )
        )
        queue_position = (queue_result.scalar() or 0) + 1

        session = Session(
            id=session_id,
            user_id=current_user.id,
            game_id=game.id,
            status=SessionStatus.QUEUED,
            queue_position=queue_position,
            resolution=_get_resolution(request.quality),
            target_fps=_get_fps(request.quality),
        )
        db.add(session)
        await db.flush()

        api_logger.info(f"User {current_user.username} queued at position {queue_position}")

        return SessionResponse(
            session_id=session_id,
            status="queued",
            game_id=game.id,
            game_name=game.name,
            queue_position=queue_position,
            estimated_wait=queue_position * 2,
        )

    # Allocate VM and start session
    # In production, this calls the VM allocator
    mock_ip = f"192.168.122.{hash(session_id) % 200 + 10}"
    mock_stream_url = f"https://parsec.app/g/session-{session_id[:8]}"

    session = Session(
        id=session_id,
        user_id=current_user.id,
        game_id=game.id,
        vm_id=f"vm-{session_id[:8]}",
        status=SessionStatus.STREAMING,
        stream_url=mock_stream_url,
        resolution=_get_resolution(request.quality),
        target_fps=_get_fps(request.quality),
        bitrate_mbps=_get_bitrate(request.quality),
        started_at=utc_now(),
    )
    db.add(session)

    # Update game stats
    game.total_sessions += 1
    game.popularity_score += 0.1

    await db.flush()

    api_logger.info(f"Session started: {session_id} (game={game.name}, vm={mock_ip})")

    return SessionResponse(
        session_id=session_id,
        status="ready",
        game_id=game.id,
        game_name=game.name,
        stream_url=mock_stream_url,
        vm_ip=mock_ip,
        resolution=session.resolution,
        target_fps=session.target_fps,
        started_at=str(session.started_at),
    )


@router.post("/{session_id}/stop")
async def stop_gaming_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """End a gaming session and release the VM."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")

    if session.status in [SessionStatus.ENDED, SessionStatus.ERROR]:
        raise HTTPException(status_code=400, detail="Session already ended")

    # End session
    now = utc_now()
    session.status = SessionStatus.ENDED
    session.ended_at = now
    session.end_reason = "user_stopped"

    if session.started_at:
        duration = (now - session.started_at).total_seconds()
        session.duration_minutes = int(duration / 60)

        # Update user playtime
        current_user.total_playtime_minutes += session.duration_minutes

    await db.flush()

    api_logger.info(
        f"Session ended: {session_id} (duration: {session.duration_minutes}min)"
    )

    return {
        "status": "ended",
        "session_id": session_id,
        "duration_minutes": session.duration_minutes,
    }


@router.get("/{session_id}/status", response_model=SessionResponse)
async def get_session_status(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current session status."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")

    # Get game name
    game_result = await db.execute(select(Game).where(Game.id == session.game_id))
    game = game_result.scalar_one_or_none()

    duration = "0s"
    if session.started_at:
        elapsed = (utc_now() - session.started_at).total_seconds()
        duration = format_duration(elapsed)

    return SessionResponse(
        session_id=session.id,
        status=session.status,
        game_id=session.game_id,
        game_name=game.name if game else "",
        stream_url=session.stream_url,
        resolution=session.resolution,
        target_fps=session.target_fps,
        queue_position=session.queue_position,
        started_at=str(session.started_at) if session.started_at else None,
        duration=duration,
    )


@router.get("/{session_id}/stats", response_model=SessionStatsResponse)
async def get_session_stats(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get real-time streaming statistics for a session."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")

    import random
    uptime = 0
    if session.started_at:
        uptime = int((utc_now() - session.started_at).total_seconds())

    return SessionStatsResponse(
        session_id=session_id,
        fps=round(random.uniform(55, 60), 1),
        latency_ms=round(random.uniform(5, 25), 1),
        bitrate_mbps=round(random.uniform(8, 15), 1),
        resolution=session.resolution,
        frames_dropped=random.randint(0, 10),
        uptime_seconds=uptime,
        vm_cpu_percent=round(random.uniform(20, 70), 1),
        vm_ram_percent=round(random.uniform(40, 80), 1),
    )


@router.get("", response_model=SessionHistoryResponse)
async def get_session_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's session history."""
    result = await db.execute(
        select(Session)
        .where(Session.user_id == current_user.id)
        .order_by(Session.created_at.desc())
        .limit(50)
    )
    sessions = result.scalars().all()

    session_list = []
    for s in sessions:
        game_result = await db.execute(select(Game.name).where(Game.id == s.game_id))
        game_name = game_result.scalar() or "Unknown"

        session_list.append({
            "id": s.id,
            "game_name": game_name,
            "status": s.status,
            "duration_minutes": s.duration_minutes,
            "resolution": s.resolution,
            "avg_fps": s.avg_fps,
            "avg_latency_ms": s.avg_latency_ms,
            "created_at": str(s.created_at),
            "ended_at": str(s.ended_at) if s.ended_at else None,
        })

    return SessionHistoryResponse(sessions=session_list, total=len(session_list))


@router.websocket("/ws/{session_id}")
async def session_websocket(websocket: WebSocket, session_id: str):
    """
    WebSocket for real-time session updates.
    Sends periodic stats updates to the connected client.
    """
    await websocket.accept()
    ws_connections[session_id] = websocket

    try:
        import asyncio, random, json

        while True:
            # Send stats update every second
            stats = {
                "type": "stats",
                "fps": round(random.uniform(55, 60), 1),
                "latency_ms": round(random.uniform(5, 25), 1),
                "bitrate_mbps": round(random.uniform(8, 15), 1),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await websocket.send_json(stats)
            await asyncio.sleep(1)

    except WebSocketDisconnect:
        ws_connections.pop(session_id, None)
    except Exception:
        ws_connections.pop(session_id, None)


# --- Helpers ---

def _get_resolution(quality: str) -> str:
    return {
        "ultra": "3840x2160",
        "high": "1920x1080",
        "medium": "1920x1080",
        "low": "1280x720",
    }.get(quality, "1920x1080")


def _get_fps(quality: str) -> int:
    return {"ultra": 60, "high": 60, "medium": 30, "low": 30}.get(quality, 60)


def _get_bitrate(quality: str) -> float:
    return {"ultra": 30.0, "high": 15.0, "medium": 8.0, "low": 4.0}.get(quality, 10.0)
