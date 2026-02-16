"""
Cloud Gaming Platform - VM Manager Package
"""

from backend.vm_manager.vm_controller import VMController, VMControllerError
from backend.vm_manager.vm_allocator import VMAllocator
from backend.vm_manager.image_manager import ImageManager
from backend.vm_manager.resource_monitor import ResourceMonitor
from backend.vm_manager.auto_scaler import AutoScaler

__all__ = [
    "VMController",
    "VMControllerError",
    "VMAllocator",
    "ImageManager",
    "ResourceMonitor",
    "AutoScaler",
]
