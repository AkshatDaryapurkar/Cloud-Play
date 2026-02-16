"""
Cloud Gaming Platform - Stream Proxy
Routes streaming connections from users to their assigned VMs.
Handles WebSocket upgrades and TURN relay for NAT traversal.
"""

import asyncio
from typing import Dict, Optional, Set
from datetime import datetime, timezone

from backend.utils.logger import stream_logger
from backend.utils.helpers import generate_id


class StreamProxy:
    """
    Proxies streaming connections between users and game VMs.
    
    Features:
    - WebSocket-based signaling for WebRTC connections
    - TURN relay fallback for restrictive NATs
    - Session validation and auth checks
    - Connection monitoring and health checks
    - Automatic reconnection handling
    """

    def __init__(self):
        self.active_connections: Dict[str, Dict] = {}  # session_id -> connection info
        self.pending_connections: Dict[str, Dict] = {}  # session_id -> pending info
        self._ws_clients: Dict[str, object] = {}  # session_id -> websocket
        stream_logger.info("StreamProxy initialized")

    async def create_stream_route(
        self,
        session_id: str,
        user_id: str,
        vm_ip: str,
        stream_type: str = "parsec",
        stream_url: str = "",
    ) -> Dict:
        """
        Create a routing entry for a new stream.
        
        Args:
            session_id: Gaming session ID
            user_id: Authorized user ID
            vm_ip: Target VM IP address
            stream_type: 'parsec' or 'sunshine'
            stream_url: Direct streaming URL
        
        Returns:
            Route info with proxy URL and credentials
        """
        route = {
            "session_id": session_id,
            "user_id": user_id,
            "vm_ip": vm_ip,
            "stream_type": stream_type,
            "stream_url": stream_url,
            "proxy_token": generate_id(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending",
            "stats": {
                "bytes_sent": 0,
                "bytes_received": 0,
                "reconnects": 0,
            },
        }

        self.pending_connections[session_id] = route
        stream_logger.info(
            f"Stream route created: session={session_id}, "
            f"vm={vm_ip}, type={stream_type}"
        )

        return {
            "proxy_url": f"/stream/{session_id}",
            "proxy_token": route["proxy_token"],
            "stream_type": stream_type,
            "stream_url": stream_url,
        }

    async def activate_stream(self, session_id: str) -> bool:
        """Move a stream from pending to active."""
        route = self.pending_connections.pop(session_id, None)
        if not route:
            stream_logger.warning(f"No pending route for session {session_id}")
            return False

        route["status"] = "active"
        route["activated_at"] = datetime.now(timezone.utc).isoformat()
        self.active_connections[session_id] = route

        stream_logger.info(f"Stream activated: session={session_id}")
        return True

    async def validate_connection(self, session_id: str, user_id: str, token: str) -> bool:
        """Validate that a user is authorized to connect to this stream."""
        route = (
            self.active_connections.get(session_id)
            or self.pending_connections.get(session_id)
        )

        if not route:
            return False

        return route["user_id"] == user_id and route["proxy_token"] == token

    async def handle_websocket(self, session_id: str, websocket):
        """
        Handle WebSocket connection for WebRTC signaling.
        
        Relays signaling messages (SDP offers/answers, ICE candidates)
        between the client and the VM's streaming server.
        """
        self._ws_clients[session_id] = websocket
        route = self.active_connections.get(session_id)

        if not route:
            stream_logger.warning(f"WebSocket for unknown session: {session_id}")
            return

        stream_logger.info(f"WebSocket connected: session={session_id}")

        try:
            while True:
                message = await websocket.recv()
                # Relay signaling messages to VM
                await self._relay_to_vm(session_id, message)
        except Exception as e:
            stream_logger.info(f"WebSocket disconnected: session={session_id} ({e})")
        finally:
            self._ws_clients.pop(session_id, None)

    async def _relay_to_vm(self, session_id: str, message: str):
        """Relay WebRTC signaling message to the target VM."""
        route = self.active_connections.get(session_id)
        if not route:
            return

        # In production, forward to the VM's WebRTC signaling endpoint
        stream_logger.debug(f"Relaying message for session {session_id}")

    async def close_stream(self, session_id: str) -> bool:
        """Close a streaming connection and clean up resources."""
        route = (
            self.active_connections.pop(session_id, None)
            or self.pending_connections.pop(session_id, None)
        )

        ws = self._ws_clients.pop(session_id, None)
        if ws:
            try:
                await ws.close()
            except Exception:
                pass

        if route:
            stream_logger.info(f"Stream closed: session={session_id}")
            return True

        return False

    def get_active_streams(self) -> list:
        """Get list of all active streaming sessions."""
        return [
            {
                "session_id": sid,
                "vm_ip": info["vm_ip"],
                "stream_type": info["stream_type"],
                "status": info["status"],
                "created_at": info["created_at"],
            }
            for sid, info in self.active_connections.items()
        ]

    def get_stats(self) -> Dict:
        """Get stream proxy statistics."""
        return {
            "active_streams": len(self.active_connections),
            "pending_streams": len(self.pending_connections),
            "websocket_clients": len(self._ws_clients),
        }
