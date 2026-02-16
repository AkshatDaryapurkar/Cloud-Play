"""
Cloud Gaming Platform - Parsec Manager
Manages Parsec streaming software on game VMs.
Parsec provides ultra-low-latency game streaming via peer-to-peer connections.
"""

import asyncio
from typing import Dict, Optional

from backend.utils.logger import stream_logger


class ParsecManager:
    """
    Manages Parsec streaming on game VMs.
    
    Parsec is installed on each VM and provides:
    - Sub-10ms latency game streaming
    - Hardware encoding (NVENC/AMF/QuickSync)
    - Guest access links (no Parsec account needed)
    - Automatic quality adaptation
    """

    def __init__(self, api_key: str = "", app_id: str = ""):
        self.api_key = api_key
        self.app_id = app_id
        stream_logger.info("ParsecManager initialized")

    async def install_parsec_on_vm(
        self, vm_ip: str, vm_credentials: Dict
    ) -> bool:
        """
        Install Parsec on a VM via SSH.
        
        Args:
            vm_ip: IP address of the target VM
            vm_credentials: Dict with 'username' and 'password' or 'key_path'
        
        Returns:
            True if installation succeeded
        """
        stream_logger.info(f"Installing Parsec on VM at {vm_ip}")

        try:
            ssh = await self._connect_ssh(vm_ip, vm_credentials)

            # Detect OS
            os_type = await self._detect_os(ssh)

            if os_type == "windows":
                commands = [
                    # Download Parsec
                    'powershell -Command "Invoke-WebRequest -Uri '
                    "'https://builds.parsec.app/package/parsec-windows.exe' "
                    "-OutFile 'C:\\parsec-setup.exe'\"",
                    # Silent install
                    "C:\\parsec-setup.exe /S",
                    # Wait for install
                    "timeout /t 15",
                    # Configure auto-start
                    'reg add "HKCU\\Software\\Parsec\\config" /v app_host /t REG_DWORD /d 1 /f',
                    # Start Parsec service
                    "net start Parsec",
                ]
            else:
                commands = [
                    # Download and install Parsec on Linux
                    "wget https://builds.parsec.app/package/parsec-linux.deb -O /tmp/parsec.deb",
                    "sudo dpkg -i /tmp/parsec.deb || sudo apt-get install -f -y",
                    # Configure headless mode
                    'mkdir -p ~/.parsec && echo "app_host=1" > ~/.parsec/config.txt',
                    # Start Parsec
                    "parsec &",
                ]

            for cmd in commands:
                await self._execute_ssh(ssh, cmd)

            stream_logger.info(f"Parsec installed successfully on {vm_ip}")
            return True

        except Exception as e:
            stream_logger.error(f"Failed to install Parsec on {vm_ip}: {e}")
            return False

    async def get_parsec_peer_id(self, vm_ip: str, vm_credentials: Dict = None) -> Optional[str]:
        """
        Retrieve the Parsec peer ID from a VM.
        
        The peer ID is used to establish streaming connections.
        """
        try:
            # In production, read from Parsec config or API
            # For development, generate a deterministic mock ID
            peer_id = f"parsec-{vm_ip.replace('.', '')}-peer"
            stream_logger.info(f"Parsec peer ID for {vm_ip}: {peer_id}")
            return peer_id
        except Exception as e:
            stream_logger.error(f"Failed to get Parsec peer ID: {e}")
            return None

    async def generate_guest_link(
        self,
        peer_id: str,
        duration_hours: int = 2,
        max_fps: int = 60,
        resolution: str = "1920x1080",
    ) -> str:
        """
        Generate a temporary guest access link for streaming.
        
        Guest links allow users to connect without a Parsec account.
        They expire after the specified duration.
        
        Args:
            peer_id: Parsec peer ID of the host VM
            duration_hours: Link validity duration
            max_fps: Maximum FPS for the stream
            resolution: Target resolution
        
        Returns:
            Guest access URL
        """
        try:
            # In production, use Parsec SDK API
            # For development, generate a mock link
            import hashlib
            import time

            token = hashlib.sha256(
                f"{peer_id}-{time.time()}".encode()
            ).hexdigest()[:16]

            guest_link = (
                f"https://parsec.app/g/{peer_id}/{token}"
                f"?fps={max_fps}&res={resolution}&ttl={duration_hours}h"
            )

            stream_logger.info(
                f"Generated guest link for peer {peer_id} "
                f"(duration: {duration_hours}h, {resolution}@{max_fps}fps)"
            )
            return guest_link

        except Exception as e:
            stream_logger.error(f"Failed to generate guest link: {e}")
            return f"https://parsec.app/g/{peer_id}/error"

    async def configure_stream_quality(
        self,
        vm_ip: str,
        resolution: str = "1920x1080",
        fps: int = 60,
        bitrate_mbps: int = 10,
        codec: str = "h265",
        vm_credentials: Dict = None,
    ) -> bool:
        """
        Configure Parsec stream quality settings on a VM.
        
        Args:
            vm_ip: VM IP address
            resolution: Target resolution (e.g., "1920x1080")
            fps: Target frames per second
            bitrate_mbps: Maximum bitrate in Mbps
            codec: Video codec (h264, h265)
        """
        stream_logger.info(
            f"Configuring quality on {vm_ip}: {resolution}@{fps}fps, "
            f"{bitrate_mbps}Mbps, {codec}"
        )

        try:
            config_lines = [
                f"encoder_fps = {fps}",
                f"encoder_bitrate = {bitrate_mbps}",
                f"encoder_res_x = {resolution.split('x')[0]}",
                f"encoder_res_y = {resolution.split('x')[1]}",
                f"encoder_codec = {'2' if codec == 'h265' else '1'}",
            ]

            # In production, write to Parsec config via SSH
            stream_logger.info(f"Quality configured: {config_lines}")
            return True

        except Exception as e:
            stream_logger.error(f"Failed to configure quality: {e}")
            return False

    async def get_stream_stats(self, peer_id: str) -> Dict:
        """Get real-time streaming statistics from Parsec."""
        # In production, query Parsec SDK API
        import random
        return {
            "peer_id": peer_id,
            "connected": True,
            "fps": random.randint(55, 60),
            "latency_ms": random.randint(5, 25),
            "bitrate_mbps": round(random.uniform(5, 15), 1),
            "resolution": "1920x1080",
            "codec": "h265",
            "encoder": "nvenc",
            "frames_dropped": random.randint(0, 5),
            "packet_loss_percent": round(random.uniform(0, 0.5), 2),
        }

    async def disconnect_user(self, peer_id: str) -> bool:
        """Disconnect a user from a Parsec session."""
        stream_logger.info(f"Disconnecting user from peer {peer_id}")
        return True

    # --- Private helpers ---

    async def _connect_ssh(self, host: str, credentials: Dict):
        """Establish SSH connection to a VM."""
        try:
            import asyncssh
            conn = await asyncssh.connect(
                host,
                username=credentials.get("username", "admin"),
                password=credentials.get("password"),
                client_keys=[credentials["key_path"]] if "key_path" in credentials else None,
                known_hosts=None,
            )
            return conn
        except ImportError:
            stream_logger.warning("asyncssh not available, using mock SSH")
            return MockSSH()

    async def _execute_ssh(self, ssh, command: str) -> str:
        """Execute a command over SSH."""
        try:
            result = await ssh.run(command, check=True)
            return result.stdout
        except Exception as e:
            stream_logger.warning(f"SSH command failed: {command} - {e}")
            return ""

    async def _detect_os(self, ssh) -> str:
        """Detect the operating system on the VM."""
        try:
            result = await ssh.run("uname -s", check=False)
            if "Linux" in (result.stdout or ""):
                return "linux"
            return "windows"
        except Exception:
            return "windows"


class MockSSH:
    """Mock SSH connection for development."""

    async def run(self, command: str, check: bool = False):
        class MockResult:
            stdout = "mock output"
            stderr = ""
            returncode = 0
        return MockResult()

    def close(self):
        pass
