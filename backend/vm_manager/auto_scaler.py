"""
Cloud Gaming Platform - Auto Scaler
Automatically scales VM pool based on demand and resource utilization.
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timezone, timedelta

from backend.utils.logger import vm_logger


class AutoScaler:
    """
    Periodically checks demand and resource utilization to scale the VM pool.
    
    Scale-up triggers:
    - Queue length exceeds threshold
    - Warm pool depleted
    - Predicted demand spike (time-based)
    
    Scale-down triggers:
    - Too many idle VMs
    - Low resource utilization
    - Off-peak hours
    """

    def __init__(self, vm_allocator, vm_controller, resource_monitor, config: Dict):
        self.vm_allocator = vm_allocator
        self.vm_controller = vm_controller
        self.resource_monitor = resource_monitor
        self.config = config

        # Scaling parameters
        self.queue_threshold = config.get("autoscale_queue_threshold", 3)
        self.idle_threshold = config.get("autoscale_idle_threshold", 2)
        self.check_interval = config.get("autoscale_check_interval", 30)
        self.max_vms = config.get("vm_max_count", 10)
        self.warm_pool_size = config.get("vm_warm_pool_size", 2)

        # State
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._last_scale_action: Optional[datetime] = None
        self._cooldown_seconds = 60  # Min time between scale actions
        self._scale_history: List[Dict] = []

        vm_logger.info(
            f"AutoScaler initialized (queue_thresh={self.queue_threshold}, "
            f"idle_thresh={self.idle_threshold}, interval={self.check_interval}s)"
        )

    async def start(self):
        """Start the auto-scaler background task."""
        if self._running:
            vm_logger.warning("AutoScaler already running")
            return

        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        vm_logger.info("AutoScaler started")

    async def stop(self):
        """Stop the auto-scaler."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        vm_logger.info("AutoScaler stopped")

    async def _run_loop(self):
        """Main loop that periodically checks and scales."""
        while self._running:
            try:
                await self.check_and_scale()
            except Exception as e:
                vm_logger.error(f"AutoScaler error: {e}")

            await asyncio.sleep(self.check_interval)

    async def check_and_scale(self) -> Dict:
        """
        Evaluate current state and take scaling action if needed.
        
        Returns:
            Dict with action taken and reasoning
        """
        # Check cooldown
        if self._last_scale_action:
            elapsed = (datetime.now(timezone.utc) - self._last_scale_action).total_seconds()
            if elapsed < self._cooldown_seconds:
                return {"action": "none", "reason": "cooldown"}

        # Gather metrics
        queue_length = self.vm_allocator.get_queue_length()
        idle_count = self.vm_allocator.get_idle_vm_count()
        active_count = self.vm_allocator.get_active_session_count()
        total_vms = active_count + idle_count

        host_stats = await self.resource_monitor.get_host_stats()
        trend = await self.resource_monitor.get_resource_trend()

        result = await self._evaluate_scaling(
            queue_length=queue_length,
            idle_count=idle_count,
            active_count=active_count,
            total_vms=total_vms,
            host_stats=host_stats,
            trend=trend,
        )

        if result["action"] != "none":
            self._last_scale_action = datetime.now(timezone.utc)
            self._scale_history.append({
                **result,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            # Keep only last 100 actions
            if len(self._scale_history) > 100:
                self._scale_history = self._scale_history[-100:]

        return result

    async def _evaluate_scaling(
        self,
        queue_length: int,
        idle_count: int,
        active_count: int,
        total_vms: int,
        host_stats: Dict,
        trend: Dict,
    ) -> Dict:
        """Evaluate whether to scale up, down, or do nothing."""

        # --- SCALE UP conditions ---

        # 1. Long queue
        if queue_length > self.queue_threshold and total_vms < self.max_vms:
            can_allocate = await self.resource_monitor.can_allocate(2048, 2)
            if can_allocate["allowed"]:
                await self._scale_up(reason=f"Queue length ({queue_length}) exceeds threshold")
                return {
                    "action": "scale_up",
                    "reason": f"Queue has {queue_length} users waiting",
                    "queue_length": queue_length,
                }

        # 2. Warm pool depleted
        if idle_count < self.warm_pool_size and total_vms < self.max_vms:
            if queue_length > 0:
                can_allocate = await self.resource_monitor.can_allocate(2048, 2)
                if can_allocate["allowed"]:
                    await self._scale_up(reason="Warm pool depleted with queued users")
                    return {
                        "action": "scale_up",
                        "reason": f"Warm pool ({idle_count}) below target ({self.warm_pool_size})",
                    }

        # 3. Rising demand trend
        if trend.get("trend") == "increasing" and queue_length > 0:
            can_allocate = await self.resource_monitor.can_allocate(2048, 2)
            if can_allocate["allowed"] and total_vms < self.max_vms:
                await self._scale_up(reason="Rising demand detected")
                return {
                    "action": "scale_up",
                    "reason": "Demand trend increasing with active queue",
                }

        # --- SCALE DOWN conditions ---

        # 4. Too many idle VMs
        if idle_count > self.idle_threshold and queue_length == 0:
            await self._scale_down(reason=f"Excess idle VMs ({idle_count})")
            return {
                "action": "scale_down",
                "reason": f"Idle VMs ({idle_count}) exceed threshold ({self.idle_threshold})",
            }

        # 5. High resource usage with no queue (protect host)
        cpu_usage = host_stats.get("cpu", {}).get("percent", 0)
        ram_usage = host_stats.get("memory", {}).get("percent", 0)

        if (cpu_usage > 90 or ram_usage > 90) and idle_count > 0 and queue_length == 0:
            await self._scale_down(reason=f"High resource usage (CPU: {cpu_usage}%, RAM: {ram_usage}%)")
            return {
                "action": "scale_down",
                "reason": f"Host under pressure (CPU: {cpu_usage}%, RAM: {ram_usage}%)",
            }

        return {"action": "none", "reason": "No scaling needed"}

    async def _scale_up(self, reason: str):
        """Create a new VM to handle demand."""
        vm_logger.info(f"SCALE UP: {reason}")
        # The actual VM creation happens through the allocator when the
        # next queued user is processed. Here we just log the decision.
        # In production, we could pre-create VMs for the warm pool.

    async def _scale_down(self, reason: str):
        """Remove the oldest idle VM."""
        vm_logger.info(f"SCALE DOWN: {reason}")

        # Find and destroy oldest idle VM
        idle_vms = self.vm_allocator.idle_vms
        if not idle_vms:
            return

        # Get the oldest idle VM
        oldest_name = min(
            idle_vms.keys(),
            key=lambda k: idle_vms[k].get("released_at", datetime.min.replace(tzinfo=timezone.utc)),
        )

        vm_logger.info(f"Destroying idle VM '{oldest_name}'")
        await self.vm_controller.destroy_vm(oldest_name)
        self.vm_allocator.idle_vms.pop(oldest_name, None)

    def get_scaling_history(self, limit: int = 20) -> List[Dict]:
        """Get recent scaling actions."""
        return self._scale_history[-limit:]

    def get_status(self) -> Dict:
        """Get auto-scaler status."""
        return {
            "running": self._running,
            "check_interval_seconds": self.check_interval,
            "queue_threshold": self.queue_threshold,
            "idle_threshold": self.idle_threshold,
            "max_vms": self.max_vms,
            "warm_pool_target": self.warm_pool_size,
            "cooldown_seconds": self._cooldown_seconds,
            "last_action": self._scale_history[-1] if self._scale_history else None,
            "total_actions": len(self._scale_history),
        }
