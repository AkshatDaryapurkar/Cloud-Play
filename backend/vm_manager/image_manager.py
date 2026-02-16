"""
Cloud Gaming Platform - Image Manager
Manages golden VM image templates and their lifecycle.
"""

import asyncio
import os
from typing import Dict, List, Optional
from datetime import datetime, timezone

from backend.utils.logger import vm_logger


class ImageManager:
    """
    Manages VM golden images (templates) used to create game VMs.
    
    Responsibilities:
    - Register and track available templates
    - Create new golden images from running VMs
    - Validate template integrity
    - Clean up old/unused templates
    """

    def __init__(self, images_path: str = "/var/lib/libvirt/images"):
        self.images_path = images_path
        self.templates: Dict[str, Dict] = {}
        vm_logger.info(f"ImageManager initialized (path: {images_path})")

    async def register_template(
        self,
        name: str,
        description: str,
        game_ids: List[str],
        ram_mb: int = 2048,
        vcpus: int = 2,
        disk_gb: int = 20,
        os_type: str = "windows10",
    ) -> Dict:
        """
        Register a golden image template.
        
        Args:
            name: Unique template name
            description: Human-readable description
            game_ids: List of game IDs pre-installed in this template
            ram_mb: Recommended RAM allocation
            vcpus: Recommended vCPU count
            disk_gb: Disk size of the template
            os_type: Operating system type
        
        Returns:
            Template registration info
        """
        template = {
            "name": name,
            "description": description,
            "game_ids": game_ids,
            "ram_mb": ram_mb,
            "vcpus": vcpus,
            "disk_gb": disk_gb,
            "os_type": os_type,
            "disk_path": os.path.join(self.images_path, f"{name}.qcow2"),
            "registered_at": datetime.now(timezone.utc).isoformat(),
            "clone_count": 0,
            "is_valid": True,
        }

        self.templates[name] = template
        vm_logger.info(f"Template '{name}' registered ({os_type}, {disk_gb}GB)")
        return template

    async def get_template(self, name: str) -> Optional[Dict]:
        """Get template info by name."""
        return self.templates.get(name)

    async def get_template_for_game(self, game_id: str) -> Optional[Dict]:
        """Find the best template for a specific game."""
        for template in self.templates.values():
            if game_id in template.get("game_ids", []):
                return template
        return None

    async def list_templates(self) -> List[Dict]:
        """List all registered templates."""
        return list(self.templates.values())

    async def create_golden_image(
        self, vm_name: str, template_name: str, vm_controller
    ) -> bool:
        """
        Create a golden image from a running VM.
        Shuts down the VM, creates a snapshot, and registers it as a template.
        
        Args:
            vm_name: Name of the source VM
            template_name: Name for the new template
            vm_controller: VMController instance
        """
        vm_logger.info(f"Creating golden image '{template_name}' from VM '{vm_name}'")

        try:
            # Shutdown VM cleanly
            await vm_controller.stop_vm(vm_name)
            await asyncio.sleep(10)  # Wait for clean shutdown

            # Create snapshot
            await vm_controller.snapshot_vm(vm_name, f"golden-{template_name}")

            # Copy disk as template
            src_path = os.path.join(self.images_path, f"{vm_name}.qcow2")
            dst_path = os.path.join(self.images_path, f"{template_name}.qcow2")

            process = await asyncio.create_subprocess_exec(
                "cp", "--reflink=auto", src_path, dst_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await process.communicate()

            vm_logger.info(f"Golden image '{template_name}' created successfully")
            return True

        except Exception as e:
            vm_logger.error(f"Failed to create golden image: {e}")
            return False

    async def validate_template(self, name: str) -> bool:
        """Check if a template's disk image exists and is valid."""
        template = self.templates.get(name)
        if not template:
            return False

        disk_path = template["disk_path"]
        exists = await asyncio.to_thread(os.path.exists, disk_path)

        if not exists:
            vm_logger.warning(f"Template '{name}' disk not found: {disk_path}")
            template["is_valid"] = False
            return False

        # Verify with qemu-img
        try:
            process = await asyncio.create_subprocess_exec(
                "qemu-img", "check", disk_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()
            is_valid = process.returncode == 0
            template["is_valid"] = is_valid
            return is_valid
        except FileNotFoundError:
            # qemu-img not available, just check file exists
            template["is_valid"] = exists
            return exists

    async def delete_template(self, name: str) -> bool:
        """Remove a template and its disk image."""
        template = self.templates.pop(name, None)
        if not template:
            return False

        try:
            disk_path = template["disk_path"]
            if os.path.exists(disk_path):
                await asyncio.to_thread(os.remove, disk_path)
            vm_logger.info(f"Template '{name}' deleted")
            return True
        except Exception as e:
            vm_logger.error(f"Failed to delete template '{name}': {e}")
            return False

    async def get_disk_usage(self) -> Dict:
        """Get disk usage statistics for the images directory."""
        try:
            import shutil
            usage = shutil.disk_usage(self.images_path)
            return {
                "total_gb": round(usage.total / (1024**3), 1),
                "used_gb": round(usage.used / (1024**3), 1),
                "free_gb": round(usage.free / (1024**3), 1),
                "percent_used": round((usage.used / usage.total) * 100, 1),
                "template_count": len(self.templates),
            }
        except Exception:
            return {"error": "Unable to read disk usage"}

    def seed_default_templates(self):
        """Register default templates for development."""
        defaults = [
            {
                "name": "win10-retro-gaming",
                "description": "Windows 10 with classic games (Doom, Stardew Valley, Terraria)",
                "game_ids": ["doom-1993", "stardew-valley", "terraria"],
                "ram_mb": 1024,
                "vcpus": 1,
                "disk_gb": 15,
                "os_type": "windows10",
            },
            {
                "name": "win10-mid-gaming",
                "description": "Windows 10 with mid-range games (Minecraft, Portal, CS 1.6)",
                "game_ids": ["minecraft", "portal", "cs-16"],
                "ram_mb": 2048,
                "vcpus": 2,
                "disk_gb": 25,
                "os_type": "windows10",
            },
            {
                "name": "linux-retro",
                "description": "Linux with RetroArch emulators (SNES, Genesis, NES)",
                "game_ids": ["retroarch-snes", "retroarch-genesis", "retroarch-nes"],
                "ram_mb": 512,
                "vcpus": 1,
                "disk_gb": 10,
                "os_type": "linux",
            },
        ]

        for tpl in defaults:
            self.templates[tpl["name"]] = {
                **tpl,
                "disk_path": os.path.join(self.images_path, f"{tpl['name']}.qcow2"),
                "registered_at": datetime.now(timezone.utc).isoformat(),
                "clone_count": 0,
                "is_valid": True,
            }

        vm_logger.info(f"Seeded {len(defaults)} default templates")
