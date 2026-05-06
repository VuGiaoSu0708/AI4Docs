from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Document, Task
from app.schemas import TranslationRequest
from app.tasks.celery_app import translate_document_task

router = APIRouter()


@router.post("/{document_id}")
async def translate_document(
    document_id: str,
    request: TranslationRequest,
    db: AsyncSession = Depends(get_db),
):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    task = Task(
        project_id=document.project_id,
        task_type="translate",
        status="pending",
        total_steps=document.page_count or 1,
        llm_config_id=request.llm_config_id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    translate_document_task.delay(
        task_id=str(task.id),
        document_id=document_id,
        target_language=request.target_language,
        llm_config_id=request.llm_config_id,
    )

    return {
        "task_id": str(task.id),
        "status": task.status,
        "message": "Translation queued",
    }
