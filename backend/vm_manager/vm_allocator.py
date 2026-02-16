"""
Cloud Gaming Platform - VM Allocator
Smart allocation logic: finds idle VMs, creates on demand, queues users.
"""

import asyncio
from typing import Optional, Dict, List
from datetime import datetime, timezone
from collections import defaultdict

from backend.utils.logger import vm_logger
from backend.utils.helpers import generate_id, calculate_estimated_wait


class VMAllocator:
    """
    Manages VM allocation for gaming sessions.
    
    Allocation strategy:
    1. Reuse idle VMs with the requested game already installed
    2. Create new VMs from templates if capacity allows
    3. Queue users when at capacity
    
    Pool management:
    - Warm pool: VMs kept running for instant access
    - Cold pool: Templates that spin up on demand
    - Release policy: keep warm, pause, or destroy after session
    """

    def __init__(self, vm_controller, db_session_factory, config):
        self.vm_controller = vm_controller
        self.db_session_factory = db_session_factory
        self.config = config

        # In-memory tracking
        self.active_sessions: Dict[str, Dict] = {}  # session_id -> session info
        self.vm_assignments: Dict[str, str] = {}  # vm_name -> user_id
        self.user_queues: Dict[str, List[Dict]] = defaultdict(list)  # game_id -> queue
        self.idle_vms: Dict[str, Dict] = {}  # vm_name -> vm info with game_id

        vm_logger.info("VMAllocator initialized")

    async def allocate_vm_for_game(self, user_id: str, game_id: str, game_template: Dict) -> Dict:
        """
        Smart VM allocation for a gaming session.
        
        Args:
            user_id: ID of the requesting user
            game_id: ID of the game to play
            game_template: Game template config (name, ram_mb, vcpus)
        
        Returns:
            Dict with allocation result:
            - status: 'ready' | 'creating' | 'queued'
            - vm details if ready
            - queue position if queued
        """
        vm_logger.info(f"Allocating VM for user={user_id}, game={game_id}")

        # 1. Check for existing session
        existing = self._find_user_session(user_id, game_id)
        if existing:
            vm_logger.info(f"User {user_id} has existing session for game {game_id}")
            return {
                "status": "ready",
                "vm_name": existing["vm_name"],
                "ip": existing.get("ip"),
                "parsec_peer_id": existing.get("parsec_peer_id"),
                "session_id": existing.get("session_id"),
            }

        # 2. Find idle VM with this game
        idle_vm = self._find_idle_vm_with_game(game_id)
        if idle_vm:
            vm_logger.info(f"Found idle VM '{idle_vm['name']}' with game {game_id}")
            await self._assign_vm_to_user(idle_vm["name"], user_id, game_id)
            return {
                "status": "ready",
                "vm_name": idle_vm["name"],
                "ip": idle_vm.get("ip"),
                "parsec_peer_id": idle_vm.get("parsec_peer_id"),
            }

        # 3. Check capacity and create new VM
        if await self.can_create_new_vm():
            vm_name = f"game-{game_id[:8]}-{generate_id()[:8]}"
            vm_logger.info(f"Creating new VM '{vm_name}' for game {game_id}")

            try:
                vm_info = await self.vm_controller.create_vm_from_template(
                    template_name=game_template.get("template_name", "default"),
                    vm_name=vm_name,
                    ram_mb=game_template.get("required_ram_mb", 2048),
                    vcpus=game_template.get("required_vcpus", 2),
                    disk_gb=game_template.get("required_disk_gb", 20),
                )

                await self._assign_vm_to_user(vm_name, user_id, game_id)

                return {
                    "status": "ready",
                    "vm_name": vm_name,
                    "ip": vm_info.get("ip"),
                    "vnc_port": vm_info.get("vnc_port"),
                }

            except Exception as e:
                vm_logger.error(f"Failed to create VM: {e}")
                # Fall through to queue
                pass

        # 4. Queue the user
        queue_position = self._add_to_queue(user_id, game_id)
        estimated_wait = calculate_estimated_wait(queue_position)

        vm_logger.info(
            f"User {user_id} queued for game {game_id} "
            f"(position: {queue_position}, est. wait: {estimated_wait}min)"
        )

        return {
            "status": "queued",
            "position": queue_position,
            "estimated_wait": estimated_wait,
        }

    async def release_vm(self, vm_name: str, user_id: str, policy: str = "warm"):
        """
        Release a VM after a user session ends.
        
        Args:
            vm_name: Name of the VM to release
            user_id: ID of the user releasing the VM
            policy: Release policy - 'warm' (keep running), 'pause', 'destroy'
        """
        vm_logger.info(f"Releasing VM '{vm_name}' (user={user_id}, policy={policy})")

        # Remove assignment
        self.vm_assignments.pop(vm_name, None)

        # Remove from active sessions
        sessions_to_remove = [
            sid for sid, info in self.active_sessions.items()
            if info.get("vm_name") == vm_name and info.get("user_id") == user_id
        ]
        for sid in sessions_to_remove:
            del self.active_sessions[sid]

        # Check queue for this game
        game_id = None
        for gid, queue in self.user_queues.items():
            for entry in queue:
                if entry.get("vm_name") == vm_name:
                    game_id = gid
                    break

        # If someone is waiting, assign to them
        if game_id and self.user_queues.get(game_id):
            next_user = self.user_queues[game_id].pop(0)
            await self._assign_vm_to_user(vm_name, next_user["user_id"], game_id)
            vm_logger.info(
                f"VM '{vm_name}' reassigned to queued user {next_user['user_id']}"
            )
            return

        # Apply release policy
        if policy == "warm":
            # Keep VM running in idle pool
            self.idle_vms[vm_name] = {
                "name": vm_name,
                "game_id": game_id,
                "ip": await self.vm_controller.get_vm_ip(vm_name),
                "released_at": datetime.now(timezone.utc),
            }
            vm_logger.info(f"VM '{vm_name}' moved to warm idle pool")

        elif policy == "pause":
            await self.vm_controller.pause_vm(vm_name)
            vm_logger.info(f"VM '{vm_name}' paused")

        elif policy == "destroy":
            await self.vm_controller.destroy_vm(vm_name)
            vm_logger.info(f"VM '{vm_name}' destroyed")

    async def can_create_new_vm(self) -> bool:
        """Check if host has resources to create another VM."""
        total_vms = len(self.vm_assignments) + len(self.idle_vms)
        max_vms = self.config.get("vm_max_count", 10)

        if total_vms >= max_vms:
            vm_logger.warning(f"VM capacity reached: {total_vms}/{max_vms}")
            return False

        # Also check host resources via resource monitor
        try:
            import psutil
            cpu_percent = psutil.cpu_percent()
            ram = psutil.virtual_memory()

            if cpu_percent > self.config.get("max_cpu_percent", 80):
                vm_logger.warning(f"CPU too high for new VM: {cpu_percent}%")
                return False

            if ram.percent > self.config.get("max_ram_percent", 85):
                vm_logger.warning(f"RAM too high for new VM: {ram.percent}%")
                return False
        except ImportError:
            pass

        return True

    def get_queue_length(self, game_id: Optional[str] = None) -> int:
        """Get total queue length or for a specific game."""
        if game_id:
            return len(self.user_queues.get(game_id, []))
        return sum(len(q) for q in self.user_queues.values())

    def get_idle_vm_count(self) -> int:
        """Get number of idle VMs in warm pool."""
        return len(self.idle_vms)

    def get_active_session_count(self) -> int:
        """Get number of active gaming sessions."""
        return len(self.active_sessions)

    def get_stats(self) -> Dict:
        """Get allocator statistics."""
        return {
            "active_sessions": len(self.active_sessions),
            "idle_vms": len(self.idle_vms),
            "assigned_vms": len(self.vm_assignments),
            "total_queued": self.get_queue_length(),
            "queues_by_game": {
                gid: len(q) for gid, q in self.user_queues.items() if q
            },
        }

    # --- Private helpers ---

    def _find_user_session(self, user_id: str, game_id: str) -> Optional[Dict]:
        """Find an existing active session for this user and game."""
        for sid, info in self.active_sessions.items():
            if info.get("user_id") == user_id and info.get("game_id") == game_id:
                return info
        return None

    def _find_idle_vm_with_game(self, game_id: str) -> Optional[Dict]:
        """Find an idle VM that already has this game installed."""
        for vm_name, vm_info in list(self.idle_vms.items()):
            if vm_info.get("game_id") == game_id:
                # Remove from idle pool
                return self.idle_vms.pop(vm_name)
        return None

    async def _assign_vm_to_user(self, vm_name: str, user_id: str, game_id: str):
        """Assign a VM to a user and create a session record."""
        session_id = generate_id()
        self.vm_assignments[vm_name] = user_id
        self.active_sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "game_id": game_id,
            "vm_name": vm_name,
            "ip": await self.vm_controller.get_vm_ip(vm_name),
            "assigned_at": datetime.now(timezone.utc),
        }
        vm_logger.info(f"VM '{vm_name}' assigned to user {user_id}")

    def _add_to_queue(self, user_id: str, game_id: str) -> int:
        """Add user to the game queue. Returns queue position."""
        # Check if already in queue
        for entry in self.user_queues[game_id]:
            if entry["user_id"] == user_id:
                return self.user_queues[game_id].index(entry) + 1

        self.user_queues[game_id].append({
            "user_id": user_id,
            "queued_at": datetime.now(timezone.utc),
        })
        return len(self.user_queues[game_id])
