from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
import os

from app.database import get_db
from app.models import Document, Project
from app.schemas import DocumentResponse, PaginatedResponse
from app.core.storage import save_upload, delete_file, get_file_size
from app.tasks.celery_app import parse_document_task

router = APIRouter()

ALLOWED_TYPES = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain", "text/markdown"}


@router.get("", response_model=PaginatedResponse)
async def list_documents(
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * page_size
    query = select(Document)
    if project_id:
        query = query.where(Document.project_id == project_id)
    if status:
        query = query.where(Document.status == status)

    result = await db.execute(query.offset(offset).limit(page_size))
    items = result.scalars().all()

    count_query = select(func.count()).select_from(Document)
    if project_id:
        count_query = count_query.where(Document.project_id == project_id)
    if status:
        count_query = count_query.where(Document.status == status)
    count_result = await db.execute(count_query)
    total = count_result.scalar()

    return PaginatedResponse(
        items=[DocumentResponse.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/upload", response_model=dict, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    project_id: str = Form(...),
    language: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Determine file type
    content_type = file.content_type or ""
    ext = os.path.splitext(file.filename)[1].lower()

    if content_type not in ALLOWED_TYPES and ext not in [".pdf", ".docx", ".txt", ".md"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    file_type = "pdf" if ext == ".pdf" else "docx" if ext == ".docx" else "txt" if ext == ".txt" else "md"

    # Save file
    file_path = await save_upload(file, file.filename, "documents")
    file_size = get_file_size(file_path)

    document = Document(
        project_id=project_id,
        filename=file.filename,
        file_path=file_path,
        file_type=file_type,
        file_size=file_size,
        status="processing",
        language=language,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Queue parsing
    parse_document_task.delay(str(document.id))

    return {
        "id": str(document.id),
        "filename": document.filename,
        "status": document.status,
        "task_id": str(document.id),
    }


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Count sections
    result = await db.execute(select(func.count()).select_from(Document).where(Document.id == document_id))
    # Actually should count from document_sections
    return DocumentResponse.model_validate(document)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    delete_file(document.file_path)
    await db.delete(document)
    await db.commit()
    return None


@router.get("/{document_id}/download")
async def download_document(document_id: str, db: AsyncSession = Depends(get_db)):
    from fastapi.responses import FileResponse
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return FileResponse(document.file_path, filename=document.filename)


@router.get("/{document_id}/images/{image_name}")
async def get_document_image(document_id: str, image_name: str, db: AsyncSession = Depends(get_db)):
    from fastapi.responses import FileResponse
    from pathlib import Path

    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    img_dir = Path(document.file_path).parent / f"{document.id}_images"
    img_path = img_dir / image_name

    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(str(img_path))
