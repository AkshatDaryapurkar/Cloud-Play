"""
Cloud Gaming Platform - Quality Adapter
Dynamically adjusts streaming quality based on network conditions.
"""

from typing import Dict
from backend.utils.logger import stream_logger


class QualityAdapter:
    """
    Monitors network conditions and adapts streaming parameters.
    
    Quality presets:
    - Ultra:  4K@60fps, 30Mbps
    - High:   1080p@60fps, 15Mbps
    - Medium: 1080p@30fps, 8Mbps
    - Low:    720p@30fps, 4Mbps
    - Auto:   Dynamically adjusted
    """

    PRESETS = {
        "ultra": {"resolution": "3840x2160", "fps": 60, "bitrate_mbps": 30, "codec": "h265"},
        "high": {"resolution": "1920x1080", "fps": 60, "bitrate_mbps": 15, "codec": "h265"},
        "medium": {"resolution": "1920x1080", "fps": 30, "bitrate_mbps": 8, "codec": "h264"},
        "low": {"resolution": "1280x720", "fps": 30, "bitrate_mbps": 4, "codec": "h264"},
    }

    def __init__(self):
        self._session_quality: Dict[str, Dict] = {}
        stream_logger.info("QualityAdapter initialized")

    def get_preset(self, preset_name: str) -> Dict:
        """Get quality settings for a named preset."""
        return self.PRESETS.get(preset_name, self.PRESETS["high"]).copy()

    async def adapt_quality(self, session_id: str, network_stats: Dict) -> Dict:
        """
        Analyze network conditions and recommend quality settings.
        
        Args:
            session_id: Gaming session ID
            network_stats: Current network metrics (latency, jitter, bandwidth)
        
        Returns:
            Recommended quality settings
        """
        latency = network_stats.get("latency_ms", 50)
        bandwidth = network_stats.get("bandwidth_mbps", 10)
        packet_loss = network_stats.get("packet_loss_percent", 0)
        jitter = network_stats.get("jitter_ms", 5)

        # Score: lower is worse
        score = 100
        score -= max(0, latency - 20) * 0.5
        score -= packet_loss * 20
        score -= max(0, jitter - 5) * 2

        if bandwidth < 5:
            score -= 30
        elif bandwidth < 10:
            score -= 15

        # Map score to preset
        if score >= 85 and bandwidth >= 25:
            preset = "ultra"
        elif score >= 65 and bandwidth >= 12:
            preset = "high"
        elif score >= 40 and bandwidth >= 6:
            preset = "medium"
        else:
            preset = "low"

        quality = self.get_preset(preset)
        quality["preset"] = preset
        quality["score"] = round(score, 1)

        # Clamp bitrate to available bandwidth
        quality["bitrate_mbps"] = min(quality["bitrate_mbps"], bandwidth * 0.8)

        self._session_quality[session_id] = quality

        stream_logger.info(
            f"Quality adapted for session {session_id}: "
            f"{preset} (score: {score:.0f}, latency: {latency}ms)"
        )

        return quality

    def get_session_quality(self, session_id: str) -> Dict:
        """Get current quality settings for a session."""
        return self._session_quality.get(session_id, self.get_preset("high"))
