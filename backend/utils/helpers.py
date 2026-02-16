"""
Cloud Gaming Platform - Utility Helpers
Common helper functions used across the application.
"""

import uuid
import hashlib
import secrets
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional


def generate_id() -> str:
    """Generate a unique ID string."""
    return str(uuid.uuid4())


def generate_session_token(length: int = 64) -> str:
    """Generate a cryptographically secure session token."""
    return secrets.token_urlsafe(length)


def hash_string(value: str) -> str:
    """Create a SHA-256 hash of a string."""
    return hashlib.sha256(value.encode()).hexdigest()


def utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def format_duration(seconds: float) -> str:
    """Format seconds into human-readable duration string."""
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def format_bytes(bytes_value: int) -> str:
    """Format bytes into human-readable size string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if bytes_value < 1024:
            return f"{bytes_value:.1f} {unit}"
        bytes_value /= 1024
    return f"{bytes_value:.1f} PB"


def calculate_estimated_wait(queue_position: int, avg_session_minutes: int = 30) -> int:
    """
    Estimate wait time in minutes based on queue position.
    Assumes some sessions will end naturally.
    """
    return max(1, int(queue_position * (avg_session_minutes * 0.3)))


async def retry_async(
    func,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,),
):
    """
    Retry an async function with exponential backoff.
    
    Args:
        func: Async callable to retry
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff: Multiplier for delay between retries
        exceptions: Tuple of exceptions to catch
    
    Returns:
        Result of the function call
    """
    last_exception = None
    current_delay = delay

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except exceptions as e:
            last_exception = e
            if attempt < max_retries:
                await asyncio.sleep(current_delay)
                current_delay *= backoff

    raise last_exception


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp a value between min and max."""
    return max(min_val, min(value, max_val))


def sanitize_vm_name(name: str) -> str:
    """Sanitize a string for use as a VM name."""
    sanitized = "".join(c if c.isalnum() or c in "-_" else "-" for c in name.lower())
    return sanitized[:63]  # libvirt name limit
