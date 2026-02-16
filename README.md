# 🎮 Cloud Play: Simplified Remote Play Utility

Cloud Play is a minimalist, professional utility for hosting game sessions from a high-end VM (or local PC) and sharing access via a single "Remote Play Link". No complex registration, no multi-step setup—just host, share, and play.

## ✨ Key Features

- **Remote Play Links**: Generate a unique, temporary URL to share with a friend.
- **Guest-First Design**: Invited friends join the stream instantly—no account required.
- **Minimal HUD**: Real-time streaming stats (Bitrate, Latency, FPS) and VM resource monitors (CPU/RAM).
- **Security**: Token-based invite system with automatic link expiration.

## 🏗️ Technical Architecture

- **Backend**: Python (FastAPI) with SQLAlchemy & SQLite.
- **Frontend**: React (Vite) with Vanilla CSS (Glassmorphism design).
- **Streaming**: Orchestrates connections for Moonlight/Sunshine hosts.

## 🚀 Quick Start

### 1. Requirements
- Python 3.10+
- Node.js 18+
- [Sunshine](https://app.lizardbyte.dev/Sunshine/) installed on the Host VM/PC.

### 2. Installations

**Backend:**
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 3. Usage
1. Open [http://localhost:5173](http://localhost:5173).
2. Start a game session.
3. Click the **"Share Invite"** button in the player controls.
4. Send the copied link to a friend!

## 🧪 For Developers
Check out the `docs/` directory for:
- [Custom Games Guide](docs/custom_games_guide.md): Adding your own games.
- [Hosting Guide](docs/hosting_guide.md): Setting up your Windows VM/PC as a host.

## 📄 License
MIT License. Created with ❤️ for cloud gaming enthusiasts.
