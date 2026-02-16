"""
Cloud Gaming Platform - FastAPI Application
Main entry point with CORS, middleware, lifespan, and route registration.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database.db import init_db, close_db
from backend.api.routes import auth_router, games_router, sessions_router, admin_router, invites_router
from backend.api.middleware.rate_limiter import RateLimiter
from backend.utils.config import settings
from backend.utils.logger import api_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    api_logger.info("🚀 Cloud Gaming Platform starting up...")
    
    # Initialize database
    await init_db()
    
    # Seed sample data
    await seed_sample_data()
    
    api_logger.info("✅ Platform ready!")
    
    yield
    
    # Shutdown
    api_logger.info("⏹️  Shutting down...")
    await close_db()
    api_logger.info("👋 Goodbye!")


# Create FastAPI app
app = FastAPI(
    title="Cloud Gaming Platform",
    description=(
        "A cloud gaming platform that spins up VMs with games installed "
        "and streams them to users in real-time."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiter
app.add_middleware(RateLimiter, default_rpm=120, burst=20)

# Register routers
app.include_router(auth_router, prefix="/api")
app.include_router(games_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(invites_router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "cloud-gaming-platform",
        "version": "1.0.0",
    }


@app.get("/")
async def root():
    """Root redirect to docs."""
    return {
        "message": "Cloud Gaming Platform API",
        "docs": "/api/docs",
        "health": "/api/health",
    }


async def seed_sample_data():
    """Seed the database with sample games for development."""
    from backend.database.db import async_session_factory
    from backend.api.models.game import Game
    from backend.api.models.user import User
    from backend.api.middleware.auth_middleware import hash_password
    from sqlalchemy import select

    async with async_session_factory() as db:
        # Check if already seeded
        result = await db.execute(select(Game).limit(1))
        if result.scalar_one_or_none():
            api_logger.info("Database already seeded")
            return

        # Create admin user
        admin = User(
            id="admin-001",
            username=settings.admin_username,
            email="admin@cloudgaming.dev",
            hashed_password=hash_password(settings.admin_password),
            display_name="Platform Admin",
            is_admin=True,
        )
        db.add(admin)

        # Create demo user
        demo = User(
            id="demo-001",
            username="demo",
            email="demo@cloudgaming.dev",
            hashed_password=hash_password("demo123"),
            display_name="Demo Player",
        )
        db.add(demo)

        # Seed games
        games = [
            Game(
                id="game-doom",
                name="DOOM (1993)",
                slug="doom-1993",
                description="The legendary first-person shooter that started it all. Fight through hordes of demons from Hell in this classic id Software masterpiece.",
                cover_image="/images/doom.jpg",
                genre="FPS",
                publisher="id Software",
                release_year=1993,
                template_name="win10-retro-gaming",
                required_ram_mb=512,
                required_vcpus=1,
                required_disk_gb=5,
                max_concurrent_sessions=10,
                popularity_score=85.0,
            ),
            Game(
                id="game-stardew",
                name="Stardew Valley",
                slug="stardew-valley",
                description="Escape to the countryside and build the farm of your dreams. Plant crops, raise animals, craft goods, and befriend the townspeople.",
                cover_image="/images/stardew.jpg",
                genre="Simulation",
                publisher="ConcernedApe",
                release_year=2016,
                template_name="win10-retro-gaming",
                required_ram_mb=1024,
                required_vcpus=1,
                required_disk_gb=8,
                max_concurrent_sessions=8,
                popularity_score=92.0,
            ),
            Game(
                id="game-minecraft",
                name="Minecraft",
                slug="minecraft",
                description="Explore infinite worlds and build everything from simple houses to grand castles. Mine resources, craft tools, and survive the night.",
                cover_image="/images/minecraft.jpg",
                genre="Sandbox",
                publisher="Mojang Studios",
                release_year=2011,
                template_name="win10-mid-gaming",
                required_ram_mb=2048,
                required_vcpus=2,
                required_disk_gb=10,
                max_concurrent_sessions=5,
                popularity_score=98.0,
            ),
            Game(
                id="game-terraria",
                name="Terraria",
                slug="terraria",
                description="Dig, fight, explore, build! The world is your canvas and the ground itself is your paint in this 2D action-adventure sandbox.",
                cover_image="/images/terraria.jpg",
                genre="Adventure",
                publisher="Re-Logic",
                release_year=2011,
                template_name="win10-retro-gaming",
                required_ram_mb=1024,
                required_vcpus=1,
                required_disk_gb=5,
                max_concurrent_sessions=8,
                popularity_score=88.0,
            ),
            Game(
                id="game-portal",
                name="Portal",
                slug="portal",
                description="Navigate test chambers using a portal gun that creates linked doorways on flat surfaces. A groundbreaking puzzle-FPS by Valve.",
                cover_image="/images/portal.jpg",
                genre="Puzzle",
                publisher="Valve",
                release_year=2007,
                template_name="win10-mid-gaming",
                required_ram_mb=2048,
                required_vcpus=2,
                required_disk_gb=8,
                max_concurrent_sessions=5,
                popularity_score=90.0,
            ),
            Game(
                id="game-undertale",
                name="Undertale",
                slug="undertale",
                description="A child falls into an underground world of monsters. Navigate bullet-hell encounters where you can choose to fight or show mercy.",
                cover_image="/images/undertale.jpg",
                genre="RPG",
                publisher="Toby Fox",
                release_year=2015,
                template_name="win10-retro-gaming",
                required_ram_mb=512,
                required_vcpus=1,
                required_disk_gb=3,
                max_concurrent_sessions=10,
                popularity_score=87.0,
            ),
            Game(
                id="game-cs16",
                name="Counter-Strike 1.6",
                slug="cs-16",
                description="The classic tactical FPS that defined competitive gaming. Choose terrorists or counter-terrorists in this legendary multiplayer shooter.",
                cover_image="/images/cs16.jpg",
                genre="FPS",
                publisher="Valve",
                release_year=2000,
                template_name="win10-mid-gaming",
                required_ram_mb=2048,
                required_vcpus=2,
                required_disk_gb=5,
                max_concurrent_sessions=5,
                popularity_score=82.0,
            ),
            Game(
                id="game-hl2",
                name="Half-Life 2",
                slug="half-life-2",
                description="Step into the shoes of Gordon Freeman in this masterful FPS. Fight the Combine oppression across City 17 with revolutionary physics gameplay.",
                cover_image="/images/hl2.jpg",
                genre="FPS",
                publisher="Valve",
                release_year=2004,
                template_name="win10-mid-gaming",
                required_ram_mb=2048,
                required_vcpus=2,
                required_disk_gb=12,
                max_concurrent_sessions=5,
                popularity_score=91.0,
            ),
            Game(
                id="game-outer-wilds",
                name="Outer Wilds",
                slug="outer-wilds",
                description="An open-world mystery about a solar system trapped in an endless time loop. Explore the depths of space and uncover the secrets of a vanished civilization.",
                cover_image="/images/outerwilds.jpg",
                genre="Exploration",
                publisher="Annapurna Interactive",
                release_year=2019,
                template_name="win10-mid-gaming",
                required_ram_mb=4096,
                required_vcpus=4,
                required_disk_gb=15,
                max_concurrent_sessions=3,
                popularity_score=95.0,
            ),
            Game(
                id="game-among-us",
                name="Among Us",
                slug="among-us",
                description="Work together with crewmates aboard a spaceship... but beware. Impostors lurk among you, sabotaging and eliminating the crew.",
                cover_image="/images/amongus.jpg",
                genre="Social Deduction",
                publisher="InnerSloth",
                release_year=2018,
                template_name="win10-mid-gaming",
                required_ram_mb=1024,
                required_vcpus=1,
                required_disk_gb=5,
                max_concurrent_sessions=8,
                popularity_score=84.0,
            ),
        ]

        for game in games:
            db.add(game)

        await db.commit()
        api_logger.info(f"Seeded {len(games)} games and 2 users")
