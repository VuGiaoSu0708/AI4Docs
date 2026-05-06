from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path

from app.database import get_db
from app.models import Document, DocumentSection, Task
from app.schemas import ExportRequest
from app.core.storage import get_storage_path
from app.tasks.celery_app import export_document_task

router = APIRouter()


@router.post("/{document_id}")
async def export_document(
    document_id: str,
    request: ExportRequest,
    db: AsyncSession = Depends(get_db),
):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    ext = request.format
    output_path = str(get_storage_path("exports", f"{document_id}_{request.mode}.{ext}"))

    task = Task(
        project_id=document.project_id,
        task_type="export",
        status="pending",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    export_document_task.delay(
        document_id=document_id,
        format=request.format,
        mode=request.mode,
        output_path=output_path,
    )

    return {
        "task_id": str(task.id),
        "status": task.status,
    }


@router.get("/{task_id}/download")
async def download_export(task_id: str, db: AsyncSession = Depends(get_db)):
    from fastapi.responses import FileResponse

    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status != "completed":
        raise HTTPException(status_code=400, detail="Export not yet complete")

    result = task.result_json or {}
    file_path = result.get("file_path")
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=404, detail="Export file not found")

    return FileResponse(file_path, filename=Path(file_path).name)
