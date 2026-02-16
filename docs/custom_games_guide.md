# Guide: Bringing Your Own Games to the Cloud

To play games you already own (like *Outer Wilds* and *Half-Life 2*) on your personal cloud platform, you need to sync the **Cloud Library** (metadata) with the **VM Image** (actual files).

---

## 1. Prepare the VM Template
Cloud gaming works by cloning a "Golden Image". You must install your games on this image first.

1.  **Launch the Template VM**: Start your `win10-mid-gaming` template in maintenance mode.
2.  **Install the Games**: 
    - Install **Steam**, **Epic**, or **GOG**.
    - Log in to your account and download *Outer Wilds* and *Half-Life 2*.
3.  **Optimize for Streaming**:
    - Ensure the games are set to run in "Borderless Windowed" mode.
    - Disable V-Sync in-game (streaming services like Parsec handle this).
4.  **Seal the Image**: Shut down the VM and save it as a new snapshot/base image.

---

## 2. Register the Game in the API
The platform needs to know the game exists to show it in your library and allocate the right resources.

### Option A: Edit the Seeds (Recommended for Dev)
I have already added *Half-Life 2* and *Outer Wilds* to [main.py](file:///c:/Users/aksha/OneDrive/Desktop/CC/cloud-gaming-platform/backend/api/main.py). Simply restart your backend server.

### Option B: Use the Admin API
You can add games dynamically while the server is running:
- **Endpoint**: `POST /api/admin/games`
- **Payload**:
```json
{
  "id": "game-outer-wilds",
  "name": "Outer Wilds",
  "template_name": "win10-mid-gaming",
  "required_ram_mb": 4096,
  "required_vcpus": 4
}
```

---

## 3. Launch & Play
1.  **Start the Platform**: Run your backend and frontend.
2.  **Login**: Your new games will now appear in the **Game Library**.
3.  **Provision**: Click "Play". The `VMAllocator` will see the game requires the `win10-mid-gaming` template and spin it up instantly.
4.  **Sync**: Since you installed them on the template, they are ready to go!

---

## 💡 Pro Tip: Cloud Saves
To keep your progress across different sessions, ensure **Steam Cloud** or **Epic Cloud Saves** are enabled in the VM template. The platform handles the VM lifecycle, but the game store handles your save data!
