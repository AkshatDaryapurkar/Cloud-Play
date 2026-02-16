"""
Cloud Gaming Platform - Configuration Module
Loads environment variables and provides typed settings.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application-wide settings loaded from environment variables."""

    # Database
    database_url: str = "sqlite+aiosqlite:///./cloud_gaming.db"

    # JWT
    jwt_secret_key: str = "dev-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # Hypervisor
    hypervisor_uri: str = "qemu:///system"
    vm_images_path: str = "/var/lib/libvirt/images"
    vm_max_count: int = 10
    vm_warm_pool_size: int = 2

    # Parsec
    parsec_api_key: str = ""
    parsec_app_id: str = ""

    # Sunshine
    sunshine_default_port: int = 47989
    sunshine_username: str = "sunshine"
    sunshine_password: str = "sunshine"

    # Resource Limits
    max_cpu_percent: float = 80.0
    max_ram_percent: float = 85.0
    max_disk_percent: float = 90.0

    # Auto-Scaler
    autoscale_check_interval: int = 30
    autoscale_queue_threshold: int = 3
    autoscale_idle_threshold: int = 2

    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Logging
    log_level: str = "INFO"

    # Admin
    admin_username: str = "admin"
    admin_password: str = "admin123"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
