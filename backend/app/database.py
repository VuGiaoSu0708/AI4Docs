from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    # Import all models so Base.metadata knows about them
    from app.models import Project, Document, DocumentSection, Task, CrawlJob, LLMConfig, Highlight, StorageAudit, WorkerNode
    async with engine.begin() as conn:
        # Enable pgvector extension first
        from sqlalchemy import text
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        # Dev migration: add llm_config_id to tasks if missing
        await conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='tasks' AND column_name='llm_config_id'
                ) THEN
                    ALTER TABLE tasks ADD COLUMN llm_config_id UUID;
                END IF;
            END $$;
        """))
        # Dev migration: add toc_json to documents if missing
        await conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='documents' AND column_name='toc_json'
                ) THEN
                    ALTER TABLE documents ADD COLUMN toc_json JSONB;
                END IF;
            END $$;
        """))
