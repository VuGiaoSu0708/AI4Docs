from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.models import Document, DocumentSection, Task
from app.schemas import DocumentSectionResponse, PaginatedResponse, TranslateSectionRequest
from app.tasks.celery_app import translate_section_task

router = APIRouter()


@router.get("/document/{document_id}", response_model=PaginatedResponse)
async def list_sections(
    document_id: str,
    language: Optional[str] = None,  # original | translated
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    offset = (page - 1) * page_size
    result = await db.execute(
        select(DocumentSection)
        .where(DocumentSection.document_id == document_id)
        .order_by(DocumentSection.section_order)
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()

    response_items = []
    for section in items:
        data = DocumentSectionResponse.model_validate(section)
        if language == "translated":
            data.content_original = data.content_translated
        response_items.append(data)

    count_result = await db.execute(
        select(DocumentSection).where(DocumentSection.document_id == document_id)
    )
    total = len(count_result.scalars().all())

    return PaginatedResponse(
        items=response_items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{section_id}", response_model=DocumentSectionResponse)
async def get_section(section_id: str, db: AsyncSession = Depends(get_db)):
    section = await db.get(DocumentSection, section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    return DocumentSectionResponse.model_validate(section)


@router.post("/{section_id}/translate")
async def translate_section(
    section_id: str,
    request: TranslateSectionRequest,
    db: AsyncSession = Depends(get_db),
):
    section = await db.get(DocumentSection, section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    if section.content_translated:
        return {"status": "skipped", "reason": "Already translated"}

    task = translate_section_task.delay(
        section_id=section_id,
        target_language=request.target_language,
        llm_config_id=request.llm_config_id,
    )
    return {"task_id": task.id, "status": "queued"}
