# Quick-Start: How to Host a Game & Share a Link

To get a game actually running in a VM and shareable via a link, follow these three steps.

## Step 1: Prepare the Host VM
The "Host" is the machine that actually runs the game.
1.  **Virtual Machine**: Ensure you have a Windows VM (recommended) with GPU-passthrough enabled.
2.  **Streaming Software**: Install **Sunshine** (host) on the VM. It works natively with our `StreamPlayer` (which uses Moonlight/WebRTC).
3.  **Setup Script**: Run the provided setup script inside the VM to optimize it for streaming:
    ```powershell
    # Run this inside your Windows VM as Administrator
    irm https://raw.githubusercontent.com/[your-repo]/main/infrastructure/scripts/setup_windows.ps1 | iex
    ```

## Step 2: Start the Session
1.  **Open the Platform**: Navigate to [http://localhost:5173](http://localhost:5173) and log in.
2.  **Launch Game**: In the **Library**, find the game (e.g., *Outer Wilds*) and click **Play Instant**.
3.  **Handshake**: Our backend will talk to your VM via the `vm_manager`. Once the heartbeat is detected, the `StreamPlayer` will load.

## Step 3: Share with a Friend
1.  **Generate Invite**: While at the game screen, look for the **Share Invite** button (Share icon) in the bottom control bar.
2.  **Copy Link**: Click it to copy a unique URL like `http://[your-ip]:5173/join/[token]`.
3.  **Send**: Send that link to your friend. They click **Join Game** and they are playing immediately!

---

> [!TIP]
> **No VM?** You can test the platform locally by setting your own PC's IP as the "VM_IP" in the database seed, allowing you to "invite" someone to play a game running directly on your desktop!
