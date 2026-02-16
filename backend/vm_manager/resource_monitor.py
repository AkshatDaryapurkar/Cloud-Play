"""
Cloud Gaming Platform - Resource Monitor
Monitors host system resources (CPU, RAM, disk, network) for capacity planning.
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timezone

from backend.utils.logger import vm_logger


class ResourceMonitor:
    """
    Monitors host system resources to inform VM allocation decisions.
    
    Tracks:
    - CPU utilization (per-core and aggregate)
    - RAM usage (total, available, per-VM)
    - Disk I/O and capacity
    - Network throughput
    - GPU utilization (if available)
    """

    def __init__(self):
        self._history: List[Dict] = []
        self._max_history = 1000
        vm_logger.info("ResourceMonitor initialized")

    async def get_host_stats(self) -> Dict:
        """
        Get comprehensive host resource statistics.
        
        Returns:
            Dict with cpu, memory, disk, network, and gpu stats
        """
        try:
            import psutil

            # CPU
            cpu_percent = psutil.cpu_percent(interval=0.5)
            cpu_freq = psutil.cpu_freq()
            cpu_count = psutil.cpu_count()
            per_cpu = psutil.cpu_percent(percpu=True)

            # Memory
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()

            # Disk
            disk = psutil.disk_usage("/")
            disk_io = psutil.disk_io_counters()

            # Network
            net_io = psutil.net_io_counters()

            stats = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "cpu": {
                    "percent": cpu_percent,
                    "per_core": per_cpu,
                    "cores": cpu_count,
                    "frequency_mhz": cpu_freq.current if cpu_freq else 0,
                    "max_frequency_mhz": cpu_freq.max if cpu_freq else 0,
                },
                "memory": {
                    "total_gb": round(mem.total / (1024**3), 2),
                    "available_gb": round(mem.available / (1024**3), 2),
                    "used_gb": round(mem.used / (1024**3), 2),
                    "percent": mem.percent,
                    "swap_total_gb": round(swap.total / (1024**3), 2),
                    "swap_used_gb": round(swap.used / (1024**3), 2),
                    "swap_percent": swap.percent,
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "used_gb": round(disk.used / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "percent": round((disk.used / disk.total) * 100, 1),
                    "read_mb": round(disk_io.read_bytes / (1024**2), 1) if disk_io else 0,
                    "write_mb": round(disk_io.write_bytes / (1024**2), 1) if disk_io else 0,
                },
                "network": {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv,
                    "sent_mb": round(net_io.bytes_sent / (1024**2), 1),
                    "recv_mb": round(net_io.bytes_recv / (1024**2), 1),
                },
            }

            # GPU (optional, requires GPUtil)
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                stats["gpu"] = [
                    {
                        "id": gpu.id,
                        "name": gpu.name,
                        "load_percent": round(gpu.load * 100, 1),
                        "memory_used_mb": gpu.memoryUsed,
                        "memory_total_mb": gpu.memoryTotal,
                        "temperature_c": gpu.temperature,
                    }
                    for gpu in gpus
                ]
            except (ImportError, Exception):
                stats["gpu"] = []

            # Store in history
            self._history.append(stats)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

            return stats

        except ImportError:
            vm_logger.warning("psutil not available, returning mock stats")
            return self._get_mock_stats()

    async def can_allocate(self, ram_mb: int, vcpus: int) -> Dict:
        """
        Check if host can allocate the requested resources.
        
        Args:
            ram_mb: Required RAM in MB
            vcpus: Required vCPU count
        
        Returns:
            Dict with 'allowed' boolean and 'reason' string
        """
        stats = await self.get_host_stats()

        available_ram_mb = stats["memory"]["available_gb"] * 1024
        if available_ram_mb < ram_mb + 512:  # Keep 512MB buffer
            return {
                "allowed": False,
                "reason": f"Insufficient RAM: {available_ram_mb:.0f}MB available, {ram_mb}MB requested",
            }

        if stats["cpu"]["percent"] > 85:
            return {
                "allowed": False,
                "reason": f"CPU too high: {stats['cpu']['percent']}%",
            }

        if stats["disk"]["percent"] > 90:
            return {
                "allowed": False,
                "reason": f"Disk too full: {stats['disk']['percent']}%",
            }

        return {"allowed": True, "reason": "Resources available"}

    async def get_resource_trend(self, minutes: int = 30) -> Dict:
        """Get resource usage trend over the last N minutes."""
        if not self._history:
            return {"cpu_avg": 0, "ram_avg": 0, "trend": "stable"}

        recent = self._history[-min(len(self._history), minutes * 2):]
        cpu_avg = sum(s["cpu"]["percent"] for s in recent) / len(recent)
        ram_avg = sum(s["memory"]["percent"] for s in recent) / len(recent)

        # Determine trend
        if len(recent) > 4:
            first_half_cpu = sum(s["cpu"]["percent"] for s in recent[: len(recent) // 2]) / (len(recent) // 2)
            second_half_cpu = sum(s["cpu"]["percent"] for s in recent[len(recent) // 2:]) / (len(recent) - len(recent) // 2)
            
            if second_half_cpu > first_half_cpu * 1.15:
                trend = "increasing"
            elif second_half_cpu < first_half_cpu * 0.85:
                trend = "decreasing"
            else:
                trend = "stable"
        else:
            trend = "stable"

        return {
            "cpu_avg": round(cpu_avg, 1),
            "ram_avg": round(ram_avg, 1),
            "trend": trend,
            "data_points": len(recent),
        }

    def _get_mock_stats(self) -> Dict:
        """Mock stats for development without psutil."""
        import random
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cpu": {
                "percent": random.uniform(15, 65),
                "per_core": [random.uniform(10, 80) for _ in range(4)],
                "cores": 4,
                "frequency_mhz": 3400,
                "max_frequency_mhz": 4200,
            },
            "memory": {
                "total_gb": 16.0,
                "available_gb": round(random.uniform(4, 12), 2),
                "used_gb": round(random.uniform(4, 12), 2),
                "percent": random.uniform(30, 75),
                "swap_total_gb": 8.0,
                "swap_used_gb": 0.5,
                "swap_percent": 6.25,
            },
            "disk": {
                "total_gb": 500.0,
                "used_gb": 250.0,
                "free_gb": 250.0,
                "percent": 50.0,
                "read_mb": 1024,
                "write_mb": 512,
            },
            "network": {
                "bytes_sent": 1073741824,
                "bytes_recv": 2147483648,
                "packets_sent": 1000000,
                "packets_recv": 2000000,
                "sent_mb": 1024,
                "recv_mb": 2048,
            },
            "gpu": [],
        }
