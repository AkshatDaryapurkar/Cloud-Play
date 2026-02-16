"""
Cloud Gaming Platform - Game Model
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, Float
from sqlalchemy.orm import relationship
from backend.database.db import Base
from backend.utils.helpers import generate_id, utc_now


class Game(Base):
    __tablename__ = "games"

    id = Column(String(36), primary_key=True, default=generate_id)
    name = Column(String(200), nullable=False, index=True)
    slug = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    cover_image = Column(String(500), nullable=True)
    banner_image = Column(String(500), nullable=True)
    genre = Column(String(100), nullable=True)
    publisher = Column(String(200), nullable=True)
    release_year = Column(Integer, nullable=True)

    # VM Requirements
    template_name = Column(String(200), nullable=False)
    required_ram_mb = Column(Integer, default=2048)
    required_vcpus = Column(Integer, default=2)
    required_disk_gb = Column(Integer, default=20)
    required_gpu = Column(Boolean, default=False)

    # Platform Metadata
    is_active = Column(Boolean, default=True)
    max_concurrent_sessions = Column(Integer, default=5)
    avg_session_minutes = Column(Integer, default=60)
    popularity_score = Column(Float, default=0.0)
    total_sessions = Column(Integer, default=0)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    sessions = relationship("Session", back_populates="game", lazy="selectin")

    def __repr__(self):
        return f"<Game(id={self.id}, name={self.name})>"
