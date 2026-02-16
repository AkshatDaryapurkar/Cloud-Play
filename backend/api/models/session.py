"""
Cloud Gaming Platform - Session Model
"""

from sqlalchemy import Column, String, Integer, DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.database.db import Base
from backend.utils.helpers import generate_id, utc_now
import enum


class SessionStatus(str, enum.Enum):
    QUEUED = "queued"
    ALLOCATING = "allocating"
    STREAMING = "streaming"
    PAUSED = "paused"
    ENDED = "ended"
    ERROR = "error"


class Session(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=generate_id)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String(36), ForeignKey("games.id"), nullable=False, index=True)
    vm_id = Column(String(36), nullable=True, index=True)

    # State
    status = Column(String(20), default=SessionStatus.ALLOCATING)
    stream_url = Column(String(500), nullable=True)
    stream_type = Column(String(20), default="parsec")

    # Quality
    resolution = Column(String(20), default="1920x1080")
    target_fps = Column(Integer, default=60)
    bitrate_mbps = Column(Float, default=10.0)

    # Metrics
    avg_fps = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    avg_bitrate_mbps = Column(Float, default=0.0)
    total_frames_dropped = Column(Integer, default=0)
    peak_latency_ms = Column(Float, default=0.0)

    # Queue
    queue_position = Column(Integer, nullable=True)

    # Timing
    created_at = Column(DateTime, default=utc_now)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=0)

    # Notes
    end_reason = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    user = relationship("User", back_populates="sessions")
    game = relationship("Game", back_populates="sessions")

    def __repr__(self):
        return f"<Session(id={self.id}, status={self.status})>"
