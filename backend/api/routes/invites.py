"""
Cloud Gaming Platform - Invite Routes
Handles generation and verification of one-time session invite links.
"""

import jwt
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database.db import get_db
from backend.api.models.session import Session as GameSession
from backend.api.middleware.auth_middleware import get_current_user
from backend.utils.config import settings
from backend.utils.logger import api_logger

router = APIRouter(prefix="/invites", tags=["invites"])

# Use a specific secret for invites or fallback to settings
INVITE_SECRET = settings.jwt_secret_key
ALGORITHM = "HS256"

@router.post("/create/{session_id}")
async def create_invite(
    session_id: str,
    expires_in_minutes: int = 60,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Generate a signed invite token for a specific session.
    Only the session owner can create invites.
    """
    # Verify session exists and belongs to user
    result = await db.execute(
        select(GameSession).where(
            GameSession.session_id == session_id,
            GameSession.user_id == current_user.id
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or access denied"
        )
    
    if session.status == "ended":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create invite for an ended session"
        )

    # Create signed token
    expiration = datetime.utcnow() + timedelta(minutes=expires_in_minutes)
    payload = {
        "session_id": session_id,
        "exp": expiration,
        "game_name": session.game_name,
        "type": "invite"
    }
    
    token = jwt.encode(payload, INVITE_SECRET, algorithm=ALGORITHM)
    
    return {
        "invite_token": token,
        "expires_at": expiration.isoformat(),
        "share_url": f"{settings.server_host}:{settings.server_port}/join/{token}" # Placeholder for frontend URL
    }

@router.get("/verify/{token}")
async def verify_invite(token: str, db: AsyncSession = Depends(get_db)):
    """
    Verify an invite token and return session details for a guest.
    """
    try:
        payload = jwt.decode(token, INVITE_SECRET, algorithms=[ALGORITHM])
        if payload.get("type") != "invite":
            raise HTTPException(status_code=400, detail="Invalid token type")
            
        session_id = payload.get("session_id")
        
        # Fetch session details
        result = await db.execute(
            select(GameSession).where(GameSession.session_id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if not session or session.status == "ended":
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Invite expired or session has ended"
            )
            
        return {
            "session_id": session.session_id,
            "game_name": session.game_name,
            "status": session.status,
            "stream_url": session.stream_url,
            "vm_ip": session.vm_ip
        }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Invite link expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid invite link")
