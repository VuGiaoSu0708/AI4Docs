from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import init_db
from app.api import projects, documents, sections, translation, crawler, agents, tasks, storage, llm_config, export_api, workers

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown


app = FastAPI(
    title=settings.app_name,
    description="AI4Docs - Document processing and agent platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - localhost only
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(projects.router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(sections.router, prefix="/api/v1/sections", tags=["sections"])
app.include_router(translation.router, prefix="/api/v1/translation", tags=["translation"])
app.include_router(crawler.router, prefix="/api/v1/crawler", tags=["crawler"])
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["tasks"])
app.include_router(storage.router, prefix="/api/v1/storage", tags=["storage"])
app.include_router(llm_config.router, prefix="/api/v1/llm-configs", tags=["llm-configs"])
app.include_router(export_api.router, prefix="/api/v1/export", tags=["export"])
app.include_router(workers.router, prefix="/api/v1/workers", tags=["workers"])


@app.get("/health")
async def health_check():
    return {"status": "ok", "app": settings.app_name}
