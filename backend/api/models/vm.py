"""
Cloud Gaming Platform - VM Model
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Float, Enum
from backend.database.db import Base
from backend.utils.helpers import generate_id, utc_now
import enum


class VMState(str, enum.Enum):
    CREATING = "creating"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"
    DESTROYING = "destroying"


class VM(Base):
    __tablename__ = "vms"

    id = Column(String(36), primary_key=True, default=generate_id)
    name = Column(String(100), unique=True, nullable=False, index=True)
    template_name = Column(String(200), nullable=False)
    game_id = Column(String(36), nullable=True, index=True)

    # State
    state = Column(String(20), default=VMState.CREATING)
    assigned_user_id = Column(String(36), nullable=True, index=True)
    is_idle = Column(Boolean, default=True)

    # Resources
    ram_mb = Column(Integer, default=2048)
    vcpus = Column(Integer, default=2)
    disk_gb = Column(Integer, default=20)

    # Network
    ip_address = Column(String(45), nullable=True)
    vnc_port = Column(Integer, nullable=True)
    streaming_port = Column(Integer, nullable=True)

    # Streaming
    parsec_peer_id = Column(String(200), nullable=True)
    sunshine_url = Column(String(500), nullable=True)
    stream_type = Column(String(20), default="parsec")

    # Metrics
    cpu_usage = Column(Float, default=0.0)
    ram_usage = Column(Float, default=0.0)
    network_in_bytes = Column(Integer, default=0)
    network_out_bytes = Column(Integer, default=0)
    uptime_seconds = Column(Integer, default=0)

    # Lifecycle
    created_at = Column(DateTime, default=utc_now)
    started_at = Column(DateTime, nullable=True)
    last_assigned_at = Column(DateTime, nullable=True)
    last_health_check = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<VM(id={self.id}, name={self.name}, state={self.state})>"
