"""
Cloud Gaming Platform - Rate Limiter Middleware
Simple in-memory rate limiter for API endpoints.
"""

import time
from collections import defaultdict
from typing import Dict, Tuple

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from backend.utils.logger import api_logger


class RateLimiter(BaseHTTPMiddleware):
    """
    Token bucket rate limiter middleware.
    
    Tracks requests per IP address and returns 429 when limits are exceeded.
    Different rate limits for different endpoint patterns.
    """

    def __init__(self, app, default_rpm: int = 60, burst: int = 10):
        super().__init__(app)
        self.default_rpm = default_rpm
        self.burst = burst
        # {ip: (tokens, last_refill_time)}
        self.buckets: Dict[str, Tuple[float, float]] = defaultdict(
            lambda: (float(burst), time.time())
        )
        # Custom limits for specific paths
        self.path_limits = {
            "/api/sessions/start": 5,       # 5 session starts per minute
            "/api/auth/register": 3,         # 3 registrations per minute
            "/api/auth/login": 10,           # 10 login attempts per minute
        }

    def _get_limit(self, path: str) -> int:
        """Get rate limit for a specific path."""
        for pattern, limit in self.path_limits.items():
            if path.startswith(pattern):
                return limit
        return self.default_rpm

    def _consume_token(self, key: str, rpm: int) -> bool:
        """
        Try to consume a token from the bucket.
        Returns True if request is allowed.
        """
        tokens, last_time = self.buckets[key]
        now = time.time()
        elapsed = now - last_time

        # Refill tokens based on elapsed time
        refill_rate = rpm / 60.0  # tokens per second
        tokens = min(float(self.burst), tokens + elapsed * refill_rate)

        if tokens >= 1:
            self.buckets[key] = (tokens - 1, now)
            return True
        else:
            self.buckets[key] = (tokens, now)
            return False

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip rate limiting for health checks and static files
        if request.url.path in ("/health", "/api/health"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        rpm = self._get_limit(path)
        bucket_key = f"{client_ip}:{path}"

        if not self._consume_token(bucket_key, rpm):
            api_logger.warning(
                f"Rate limit exceeded: {client_ip} on {path} ({rpm}/min)"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Max {rpm} requests per minute.",
                headers={"Retry-After": "60"},
            )

        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rpm)
        response.headers["X-RateLimit-Remaining"] = str(
            int(self.buckets[bucket_key][0])
        )

        return response
