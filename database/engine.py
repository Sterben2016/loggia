import os

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from database.models import Base


def _prepare_url(url: str) -> str:
    """Render/Heroku отдают URL вида postgres:// или postgresql://,
    а asyncpg требует postgresql+asyncpg://"""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


RAW_DATABASE_URL = os.getenv("DATABASE_URL", "")

if RAW_DATABASE_URL:
    DATABASE_URL = _prepare_url(RAW_DATABASE_URL)
else:
    # локальная разработка без Postgres
    DATABASE_URL = "sqlite+aiosqlite:///loggia_local.db"

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
async_session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
