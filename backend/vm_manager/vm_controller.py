"""
Cloud Gaming Platform - VM Controller
Full lifecycle management for KVM/libvirt virtual machines.
Handles creation, start/stop, destruction, snapshots, and monitoring.
"""

import asyncio
import uuid
import xml.etree.ElementTree as ET
from typing import Optional, Dict, List
from datetime import datetime, timezone

from backend.utils.logger import vm_logger
from backend.utils.helpers import generate_id, sanitize_vm_name


# VM state mapping from libvirt constants
VIR_DOMAIN_STATES = {
    0: "no_state",
    1: "running",
    2: "blocked",
    3: "paused",
    4: "shutdown",
    5: "shutoff",
    6: "crashed",
    7: "suspended",
}


class VMController:
    """
    Controls VM lifecycle through libvirt.
    
    Provides async wrappers around libvirt operations for:
    - Creating VMs from golden image templates
    - Starting, stopping, pausing, and destroying VMs
    - Snapshot management for game save states
    - Real-time resource monitoring
    - Network configuration and IP retrieval
    """

    def __init__(self, hypervisor_uri: str = "qemu:///system"):
        self.hypervisor_uri = hypervisor_uri
        self._conn = None
        vm_logger.info(f"VMController initialized with URI: {hypervisor_uri}")

    @property
    def conn(self):
        """Lazy connection to hypervisor."""
        if self._conn is None:
            try:
                import libvirt
                self._conn = libvirt.open(self.hypervisor_uri)
                vm_logger.info("Connected to hypervisor")
            except Exception as e:
                vm_logger.error(f"Failed to connect to hypervisor: {e}")
                # Return a mock for development without libvirt
                self._conn = MockLibvirtConnection()
                vm_logger.warning("Using mock libvirt connection (dev mode)")
        return self._conn

    async def create_vm_from_template(
        self,
        template_name: str,
        vm_name: str,
        ram_mb: int = 2048,
        vcpus: int = 2,
        disk_gb: int = 20,
    ) -> Dict:
        """
        Create a new VM by cloning a golden image template.
        
        Args:
            template_name: Name of the template to clone
            vm_name: Name for the new VM
            ram_mb: RAM allocation in megabytes
            vcpus: Number of virtual CPUs
            disk_gb: Disk size in gigabytes
        
        Returns:
            Dict with VM details: id, name, ip, vnc_port, state
        """
        safe_name = sanitize_vm_name(vm_name)
        vm_id = generate_id()

        vm_logger.info(
            f"Creating VM '{safe_name}' from template '{template_name}' "
            f"(RAM: {ram_mb}MB, vCPUs: {vcpus}, Disk: {disk_gb}GB)"
        )

        try:
            # Generate VM XML definition
            xml_config = self._generate_vm_xml(
                name=safe_name,
                uuid_str=vm_id,
                ram_mb=ram_mb,
                vcpus=vcpus,
                disk_path=f"/var/lib/libvirt/images/{safe_name}.qcow2",
            )

            # Clone the template disk
            await self._clone_disk(template_name, safe_name)

            # Define and start the VM
            domain = await asyncio.to_thread(
                self.conn.defineXML, xml_config
            )
            await asyncio.to_thread(domain.create)

            # Wait for VM to boot and get network info
            ip_address = await self._wait_for_ip(safe_name, timeout=120)
            vnc_port = self._get_vnc_port(domain)

            vm_logger.info(f"VM '{safe_name}' created successfully (IP: {ip_address})")

            return {
                "id": vm_id,
                "name": safe_name,
                "ip": ip_address,
                "vnc_port": vnc_port,
                "state": "running",
                "ram_mb": ram_mb,
                "vcpus": vcpus,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            vm_logger.error(f"Failed to create VM '{safe_name}': {e}")
            raise VMControllerError(f"VM creation failed: {e}")

    async def start_vm(self, vm_name: str) -> bool:
        """
        Start a stopped VM.
        
        Args:
            vm_name: Name of the VM to start
        
        Returns:
            True if started successfully
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            state, _ = domain.state()

            if VIR_DOMAIN_STATES.get(state) == "running":
                vm_logger.info(f"VM '{vm_name}' is already running")
                return True

            await asyncio.to_thread(domain.create)
            vm_logger.info(f"VM '{vm_name}' started")
            return True

        except Exception as e:
            vm_logger.error(f"Failed to start VM '{vm_name}': {e}")
            return False

    async def stop_vm(self, vm_name: str, force: bool = False) -> bool:
        """
        Stop a running VM (graceful shutdown or force destroy).
        
        Args:
            vm_name: Name of the VM to stop
            force: If True, force destroy instead of graceful shutdown
        
        Returns:
            True if stopped successfully
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)

            if force:
                await asyncio.to_thread(domain.destroy)
                vm_logger.info(f"VM '{vm_name}' force destroyed")
            else:
                await asyncio.to_thread(domain.shutdown)
                vm_logger.info(f"VM '{vm_name}' shutdown initiated")

            return True

        except Exception as e:
            vm_logger.error(f"Failed to stop VM '{vm_name}': {e}")
            return False

    async def destroy_vm(self, vm_name: str) -> bool:
        """
        Force stop and permanently delete a VM and its disk.
        
        Args:
            vm_name: Name of the VM to destroy
        
        Returns:
            True if destroyed successfully
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)

            # Stop if running
            state, _ = domain.state()
            if VIR_DOMAIN_STATES.get(state) == "running":
                await asyncio.to_thread(domain.destroy)

            # Undefine (delete)
            await asyncio.to_thread(domain.undefine)

            # Clean up disk
            await self._delete_disk(vm_name)

            vm_logger.info(f"VM '{vm_name}' destroyed and cleaned up")
            return True

        except Exception as e:
            vm_logger.error(f"Failed to destroy VM '{vm_name}': {e}")
            return False

    async def pause_vm(self, vm_name: str) -> bool:
        """Pause a running VM to conserve resources."""
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            await asyncio.to_thread(domain.suspend)
            vm_logger.info(f"VM '{vm_name}' paused")
            return True
        except Exception as e:
            vm_logger.error(f"Failed to pause VM '{vm_name}': {e}")
            return False

    async def resume_vm(self, vm_name: str) -> bool:
        """Resume a paused VM."""
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            await asyncio.to_thread(domain.resume)
            vm_logger.info(f"VM '{vm_name}' resumed")
            return True
        except Exception as e:
            vm_logger.error(f"Failed to resume VM '{vm_name}': {e}")
            return False

    async def get_vm_status(self, vm_name: str) -> Dict:
        """
        Get comprehensive VM status including resource usage.
        
        Returns:
            Dict with state, cpu_usage, ram_usage, network stats, uptime
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            state, _ = domain.state()
            info = domain.info()

            # Extract metrics
            max_mem = info[1]  # Max memory in KB
            used_mem = info[2]  # Used memory in KB
            num_cpus = info[3]
            cpu_time = info[4]  # CPU time in nanoseconds

            return {
                "name": vm_name,
                "state": VIR_DOMAIN_STATES.get(state, "unknown"),
                "cpu_count": num_cpus,
                "cpu_time_ns": cpu_time,
                "max_memory_kb": max_mem,
                "used_memory_kb": used_mem,
                "memory_percent": round((used_mem / max_mem) * 100, 1) if max_mem > 0 else 0,
                "uptime_seconds": cpu_time // 1_000_000_000 if cpu_time else 0,
            }

        except Exception as e:
            vm_logger.error(f"Failed to get status for VM '{vm_name}': {e}")
            return {"name": vm_name, "state": "error", "error": str(e)}

    async def snapshot_vm(self, vm_name: str, snapshot_name: str) -> bool:
        """
        Create a VM snapshot (game save state).
        
        Args:
            vm_name: Name of the VM
            snapshot_name: Descriptive name for the snapshot
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)

            snapshot_xml = f"""
            <domainsnapshot>
                <name>{snapshot_name}</name>
                <description>Game save state: {snapshot_name}</description>
            </domainsnapshot>
            """

            await asyncio.to_thread(
                domain.snapshotCreateXML, snapshot_xml, 0
            )
            vm_logger.info(f"Snapshot '{snapshot_name}' created for VM '{vm_name}'")
            return True

        except Exception as e:
            vm_logger.error(f"Failed to create snapshot: {e}")
            return False

    async def restore_snapshot(self, vm_name: str, snapshot_name: str) -> bool:
        """Restore a VM to a specific snapshot."""
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            snapshot = await asyncio.to_thread(
                domain.snapshotLookupByName, snapshot_name, 0
            )
            await asyncio.to_thread(domain.revertToSnapshot, snapshot, 0)

            vm_logger.info(f"VM '{vm_name}' restored to snapshot '{snapshot_name}'")
            return True

        except Exception as e:
            vm_logger.error(f"Failed to restore snapshot: {e}")
            return False

    async def list_snapshots(self, vm_name: str) -> List[str]:
        """List all snapshots for a VM."""
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)
            snapshots = domain.snapshotListNames(0)
            return list(snapshots)
        except Exception as e:
            vm_logger.error(f"Failed to list snapshots: {e}")
            return []

    async def get_vm_ip(self, vm_name: str) -> Optional[str]:
        """
        Get the IP address of a running VM.
        Uses DHCP leases or guest agent.
        """
        try:
            domain = await asyncio.to_thread(self.conn.lookupByName, vm_name)

            # Try guest agent first
            try:
                ifaces = domain.interfaceAddresses(
                    0  # VIR_DOMAIN_INTERFACE_ADDRESSES_SRC_LEASE
                )
                for iface_name, iface_info in ifaces.items():
                    if iface_name == "lo":
                        continue
                    for addr in iface_info.get("addrs", []):
                        if addr.get("type") == 0:  # IPv4
                            return addr["addr"]
            except Exception:
                pass

            # Fallback: check DHCP leases
            networks = self.conn.listNetworks()
            for net_name in networks:
                network = self.conn.networkLookupByName(net_name)
                leases = network.DHCPLeases()
                for lease in leases:
                    if lease.get("hostname") == vm_name:
                        return lease.get("ipaddr")

            return None

        except Exception as e:
            vm_logger.error(f"Failed to get IP for VM '{vm_name}': {e}")
            return None

    async def list_all_vms(self) -> List[Dict]:
        """List all VMs with basic status info."""
        try:
            domains = self.conn.listAllDomains(0)
            vms = []
            for domain in domains:
                state, _ = domain.state()
                vms.append({
                    "name": domain.name(),
                    "uuid": domain.UUIDString(),
                    "state": VIR_DOMAIN_STATES.get(state, "unknown"),
                })
            return vms
        except Exception as e:
            vm_logger.error(f"Failed to list VMs: {e}")
            return []

    # --- Private helpers ---

    def _generate_vm_xml(
        self, name: str, uuid_str: str, ram_mb: int, vcpus: int, disk_path: str
    ) -> str:
        """Generate libvirt XML domain definition."""
        ram_kb = ram_mb * 1024
        return f"""
        <domain type='kvm'>
            <name>{name}</name>
            <uuid>{uuid_str}</uuid>
            <memory unit='KiB'>{ram_kb}</memory>
            <currentMemory unit='KiB'>{ram_kb}</currentMemory>
            <vcpu placement='static'>{vcpus}</vcpu>
            <os>
                <type arch='x86_64' machine='pc-q35-8.2'>hvm</type>
                <boot dev='hd'/>
            </os>
            <features>
                <acpi/>
                <apic/>
            </features>
            <cpu mode='host-passthrough' check='none'/>
            <clock offset='utc'/>
            <devices>
                <emulator>/usr/bin/qemu-system-x86_64</emulator>
                <disk type='file' device='disk'>
                    <driver name='qemu' type='qcow2' cache='writeback'/>
                    <source file='{disk_path}'/>
                    <target dev='vda' bus='virtio'/>
                </disk>
                <interface type='network'>
                    <source network='default'/>
                    <model type='virtio'/>
                </interface>
                <graphics type='vnc' port='-1' autoport='yes' listen='0.0.0.0'/>
                <video>
                    <model type='qxl' ram='65536' vram='65536'/>
                </video>
                <channel type='unix'>
                    <target type='virtio' name='org.qemu.guest_agent.0'/>
                </channel>
                <input type='tablet' bus='usb'/>
                <input type='keyboard' bus='usb'/>
            </devices>
        </domain>
        """

    async def _clone_disk(self, template_name: str, new_name: str):
        """Clone template disk image to new VM disk."""
        import shutil
        import os

        src = f"/var/lib/libvirt/images/{template_name}.qcow2"
        dst = f"/var/lib/libvirt/images/{new_name}.qcow2"

        vm_logger.info(f"Cloning disk: {src} -> {dst}")

        # Use qemu-img for COW clone if available
        try:
            process = await asyncio.create_subprocess_exec(
                "qemu-img", "create", "-f", "qcow2",
                "-b", src, "-F", "qcow2", dst,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            if process.returncode != 0:
                raise Exception(f"qemu-img failed: {stderr.decode()}")
        except FileNotFoundError:
            # Fallback to full copy
            await asyncio.to_thread(shutil.copy2, src, dst)

    async def _delete_disk(self, vm_name: str):
        """Delete VM disk image."""
        import os
        disk_path = f"/var/lib/libvirt/images/{vm_name}.qcow2"
        try:
            await asyncio.to_thread(os.remove, disk_path)
            vm_logger.info(f"Deleted disk: {disk_path}")
        except FileNotFoundError:
            pass

    async def _wait_for_ip(self, vm_name: str, timeout: int = 120) -> Optional[str]:
        """Wait for VM to obtain an IP address."""
        elapsed = 0
        interval = 3

        while elapsed < timeout:
            ip = await self.get_vm_ip(vm_name)
            if ip:
                return ip
            await asyncio.sleep(interval)
            elapsed += interval

        vm_logger.warning(f"Timeout waiting for IP on VM '{vm_name}'")
        return None

    def _get_vnc_port(self, domain) -> Optional[int]:
        """Extract VNC port from domain XML."""
        try:
            xml_desc = domain.XMLDesc(0)
            root = ET.fromstring(xml_desc)
            graphics = root.find(".//graphics[@type='vnc']")
            if graphics is not None:
                return int(graphics.get("port", -1))
        except Exception:
            pass
        return None

    def close(self):
        """Close hypervisor connection."""
        if self._conn and hasattr(self._conn, "close"):
            self._conn.close()
            vm_logger.info("Hypervisor connection closed")


class MockLibvirtConnection:
    """Mock libvirt connection for development without KVM."""

    def __init__(self):
        self._domains = {}
        self._next_vnc = 5900
        vm_logger.info("MockLibvirtConnection created (development mode)")

    def defineXML(self, xml_str):
        root = ET.fromstring(xml_str)
        name = root.find("name").text
        domain = MockDomain(name, self._next_vnc)
        self._domains[name] = domain
        self._next_vnc += 1
        return domain

    def lookupByName(self, name):
        if name in self._domains:
            return self._domains[name]
        raise Exception(f"Domain '{name}' not found")

    def listAllDomains(self, flags):
        return list(self._domains.values())

    def listNetworks(self):
        return ["default"]

    def networkLookupByName(self, name):
        return MockNetwork()

    def close(self):
        pass


class MockDomain:
    """Mock libvirt domain for development."""

    def __init__(self, name: str, vnc_port: int):
        self._name = name
        self._uuid = str(uuid.uuid4())
        self._state = 5  # shutoff
        self._vnc_port = vnc_port
        self._snapshots = []

    def name(self):
        return self._name

    def UUIDString(self):
        return self._uuid

    def state(self):
        return (self._state, 0)

    def info(self):
        return [self._state, 2097152, 1048576, 2, 5000000000]

    def create(self):
        self._state = 1  # running

    def shutdown(self):
        self._state = 5

    def destroy(self):
        self._state = 5

    def suspend(self):
        self._state = 3

    def resume(self):
        self._state = 1

    def undefine(self):
        pass

    def XMLDesc(self, flags):
        return f"""
        <domain>
            <name>{self._name}</name>
            <devices>
                <graphics type='vnc' port='{self._vnc_port}'/>
            </devices>
        </domain>
        """

    def snapshotCreateXML(self, xml, flags):
        root = ET.fromstring(xml)
        name = root.find("name").text
        self._snapshots.append(name)

    def snapshotLookupByName(self, name, flags):
        return MockSnapshot(name)

    def revertToSnapshot(self, snapshot, flags):
        pass

    def snapshotListNames(self, flags):
        return self._snapshots

    def interfaceAddresses(self, src):
        return {
            "eth0": {
                "addrs": [{"type": 0, "addr": f"192.168.122.{hash(self._name) % 200 + 10}"}]
            }
        }


class MockSnapshot:
    def __init__(self, name):
        self._name = name


class MockNetwork:
    def DHCPLeases(self):
        return []


class VMControllerError(Exception):
    """Custom exception for VM controller errors."""
    pass
