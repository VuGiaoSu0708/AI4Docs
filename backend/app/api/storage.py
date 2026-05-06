from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from pathlib import Path

from app.database import get_db
from app.models import StorageAudit, Project
from app.schemas import StorageAuditResponse, StorageSummary, CleanupRequest, CleanupResponse, PaginatedResponse
from app.core.storage import STORAGE_PATH, cleanup_temp, list_files, get_file_size

router = APIRouter()


@router.get("/audit", response_model=PaginatedResponse)
async def list_audit(
    entity_type: Optional[str] = None,
    project_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * page_size
    query = select(StorageAudit)
    if entity_type:
        query = query.where(StorageAudit.entity_type == entity_type)
    if project_id:
        query = query.where(StorageAudit.project_id == project_id)

    result = await db.execute(query.offset(offset).limit(page_size).order_by(StorageAudit.audited_at.desc()))
    items = result.scalars().all()

    count_result = await db.execute(select(func.count()).select_from(StorageAudit))
    total = count_result.scalar()

    return PaginatedResponse(
        items=[StorageAuditResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/summary", response_model=StorageSummary)
async def storage_summary(db: AsyncSession = Depends(get_db)):
    total = 0
    by_type = {}

    for subdir in ["documents", "crawls", "exports", "temp"]:
        size = sum(f.stat().st_size for f in (STORAGE_PATH / subdir).rglob("*") if f.is_file())
        by_type[subdir] = size
        total += size

    # Per-project breakdown (eager load documents to avoid lazy load in async)
    result = await db.execute(select(Project).options(selectinload(Project.documents)))
    projects = result.scalars().all()
    by_project = []
    for project in projects:
        project_size = sum(doc.file_size for doc in project.documents)
        by_project.append({
            "project_id": str(project.id),
            "project_name": project.name,
            "size_bytes": project_size,
        })

    # Orphaned files
    orphaned = 0
    for subdir in ["temp"]:
        orphaned += sum(f.stat().st_size for f in (STORAGE_PATH / subdir).rglob("*") if f.is_file())

    def human_size(size):
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    return StorageSummary(
        total_bytes=total,
        total_human=human_size(total),
        by_type=by_type,
        by_project=by_project,
        orphaned_bytes=orphaned,
    )


@router.post("/cleanup", response_model=CleanupResponse)
async def cleanup_storage(request: CleanupRequest):
    deleted = cleanup_temp(request.delete_temp_older_than_days)
    freed = deleted * 1024 * 1024  # rough estimate
    return CleanupResponse(deleted_files=deleted, freed_bytes=freed)


@router.get("/file")
async def serve_file(path: str):
    """Serve a file from storage."""
    file_path = Path(path)
    # Security: ensure path is within STORAGE_PATH
    try:
        file_path.resolve().relative_to(STORAGE_PATH.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(file_path))
