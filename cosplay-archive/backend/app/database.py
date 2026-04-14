from sqlalchemy.ext.asyncio import AsyncSession
from app.crud import Database

# Initialize database
db = Database("sqlite+aiosqlite:///./cosplay_archive.db")


async def get_db() -> AsyncSession:
    """Dependency to get database session"""
    async for session in db.get_session():
        yield session
