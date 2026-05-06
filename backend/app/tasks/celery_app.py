import asyncio
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional
from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

logger = logging.getLogger(__name__)

from app.config import get_settings
from app.models import Task, Document, DocumentSection, CrawlJob, LLMConfig
from app.database import Base
from app.core.llm_router import LLMRouter
from app.core.document_parser import parse_document
from app.core.storage import save_upload, get_storage_path, get_file_size
from app.core.crawler_client import Crawl4AIClient
from app.core.ocr_engine import ocr_image
from app.core.agents import research_agent, summarize_agent, formula_agent
from app.core.search.semantic_search import semantic_search, keyword_search
from app.core.export.exporters import export_pdf, export_txt, export_md

settings = get_settings()

# Celery app configuration
celery_app = Celery(
    "ai4docs",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.tasks.celery_app.translate_section_task": {"queue": "translation"},
        "app.tasks.celery_app.translate_document_task": {"queue": "translation"},
        "app.tasks.celery_app.parse_document_task": {"queue": "parse"},
        "app.tasks.celery_app.crawl_content_task": {"queue": "crawl"},
        "app.tasks.celery_app.export_document_task": {"queue": "export"},
    },
)


def _async_session():
    """Create a fresh async engine + session bound to the current event loop."""
    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    return engine, session_factory


async def _update_task(session, task_id: str, **kwargs):
    """Update a Task row in the DB."""
    task = await session.get(Task, task_id)
    if task:
        for key, value in kwargs.items():
            setattr(task, key, value)
        await session.commit()


@celery_app.task(bind=True, max_retries=3)
def parse_document_task(self, document_id: str):
    """Parse uploaded document into sections with progress reporting."""
    async def _run():
        engine, AsyncSessionLocal = _async_session()
        try:
            async with AsyncSessionLocal() as session:
                doc = await session.get(Document, document_id)
                if not doc:
                    return {"error": "Document not found"}

                try:
                    parse_result = parse_document(doc.file_path, doc.file_type)
                    
                    # Parser returns (sections, toc_entries, images)
                    if isinstance(parse_result, tuple):
                        sections_data, toc_entries, images = parse_result
                    else:
                        sections_data = parse_result
                        toc_entries = None
                        images = {}
                    
                    # Save extracted images to storage
                    if images:
                        img_dir = Path(doc.file_path).parent / f"{doc.id}_images"
                        img_dir.mkdir(exist_ok=True)
                        for name, img in images.items():
                            img_path = img_dir / name
                            img.save(img_path)
                            logger.info("Saved image: %s", img_path)
                        
                        # Update img src in section HTML to API URLs
                        img_base_url = f"/api/v1/documents/{doc.id}/images"
                        for s in sections_data:
                            content = s.get("content_original", "")
                            if '<img' in content:
                                content = re.sub(
                                    r'<img([^>]+)src="([^"]+)"',
                                    rf'<img\1src="{img_base_url}/\2"',
                                    content,
                                )
                                s["content_original"] = content
                    
                    total = len(sections_data)
                    batch_size = 100
                    doc.page_count = 0

                    # Extract actual page count from PDF
                    if doc.file_type.lower() == "pdf":
                        try:
                            import fitz
                            pdf_doc = fitz.open(doc.file_path)
                            doc.page_count = len(pdf_doc)
                            pdf_doc.close()
                        except Exception:
                            pass

                    for idx in range(0, total, batch_size):
                        batch = sections_data[idx:idx + batch_size]
                        section_objs = [
                            DocumentSection(
                                document_id=doc.id,
                                section_order=s["section_order"],
                                page_number=s.get("page_number"),
                                section_type=s.get("section_type", "text"),
                                content_original=s.get("content_original"),
                                latex=s.get("latex"),
                                metadata_json=s.get("metadata_json", {}),
                            )
                            for s in batch
                        ]
                        session.add_all(section_objs)
                        await session.commit()

                        for s in batch:
                            pn = s.get("page_number") or 0
                            if pn > doc.page_count:
                                doc.page_count = pn

                        progress = int(((idx + len(batch)) / total) * 100)
                        self.update_state(
                            state="PROGRESS",
                            meta={"current": idx + len(batch), "total": total, "percent": progress},
                        )

                    # Store TOC for PDF navigation
                    if doc.file_type.lower() == "pdf" and toc_entries:
                        # Map TOC entries to section orders
                        for toc in toc_entries:
                            toc_title = toc.get("title", "").strip()
                            if not toc_title:
                                continue
                            for s in sections_data:
                                meta = s.get("metadata_json") or {}
                                heading_title = meta.get("heading_title", "").strip()
                                if heading_title == toc_title or heading_title.lower() == toc_title.lower():
                                    toc["section_order"] = s["section_order"]
                                    break
                        doc.toc_json = toc_entries

                    doc.status = "completed"
                    await session.commit()
                    return {"status": "completed", "sections": total}
                except Exception as e:
                    doc.status = "failed"
                    doc.page_count = 0
                    await session.commit()
                    raise
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def translate_section_task(self, section_id: str, target_language: str = "vi", llm_config_id: Optional[str] = None):
    """Translate a single section. Skips if already translated."""
    async def _run():
        engine, AsyncSessionLocal = _async_session()
        try:
            async with AsyncSessionLocal() as session:
                section = await session.get(DocumentSection, section_id)
                if not section:
                    return {"error": "Section not found"}
                if section.content_translated:
                    return {"status": "skipped", "reason": "Already translated"}
                if section.section_type == "formula":
                    return {"status": "skipped", "reason": "Formula section"}

                router = LLMRouter()
                client = await router.get_by_rank("high", session=session)

                prompt = f"""Translate the following text to {target_language}.
Preserve Markdown formatting. Do not translate LaTeX formulas or math expressions.

Text:
{section.content_original or ""}"""

                messages = [
                    {"role": "system", "content": "You are a professional translator."},
                    {"role": "user", "content": prompt},
                ]

                try:
                    translated = await client.chat(messages, temperature=0.3, max_tokens=4000)
                    section.content_translated = translated
                    await session.commit()
                    return {"status": "completed", "section_id": section_id}
                except Exception as e:
                    await session.rollback()
                    raise
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def translate_document_task(self, task_id: str, document_id: str, target_language: str = "vi", llm_config_id: Optional[str] = None):
    """Queue translation for each untranslated section individually."""
    async def _run():
        engine, AsyncSessionLocal = _async_session()
        try:
            async with AsyncSessionLocal() as session:
                doc = await session.get(Document, document_id)
                if not doc:
                    await _update_task(session, task_id, status="failed", error_message="Document not found")
                    return {"error": "Document not found"}

                await _update_task(session, task_id, status="running", started_at=datetime.utcnow(), current_step=0)

                result = await session.execute(
                    select(DocumentSection)
                    .where(DocumentSection.document_id == document_id)
                    .order_by(DocumentSection.section_order)
                )
                sections = result.scalars().all()
                total = len(sections)
                await _update_task(session, task_id, total_steps=total)

                queued = 0
                skipped = 0
                for section in sections:
                    if section.content_translated:
                        skipped += 1
                        continue
                    if section.section_type == "formula":
                        skipped += 1
                        continue

                    translate_section_task.apply_async(
                        args=[str(section.id), target_language, llm_config_id],
                        queue="translation",
                    )
                    queued += 1

                doc.status = "translating"
                await session.commit()

                result_payload = {
                    "status": "queued",
                    "total_sections": total,
                    "queued": queued,
                    "skipped": skipped,
                }
                await _update_task(
                    session, task_id,
                    status="completed",
                    progress_percent=100,
                    completed_at=datetime.utcnow(),
                    result_json=result_payload,
                )
                return result_payload
        except Exception as e:
            async with AsyncSessionLocal() as session:
                await _update_task(
                    session, task_id,
                    status="failed",
                    error_message=str(e),
                    result_json={"error": str(e)},
                )
            raise
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=2)
def crawl_content_task(self, task_id: str):
    """Crawl web content and store as document."""
    async def _run():
        engine, AsyncSessionLocal = _async_session()
        try:
            async with AsyncSessionLocal() as session:
                task = await session.get(Task, task_id)
                if not task or not task.crawl_job:
                    return {"error": "Task or crawl job not found"}

                crawl_job = task.crawl_job
                client = Crawl4AIClient()

                try:
                    if crawl_job.url:
                        js_code = crawl_job.settings_json.get("hook_script") if crawl_job.settings_json else None
                        result = await client.crawl(crawl_job.url, js_code=js_code)

                        content = result.get("markdown", "") or result.get("html", "")
                        crawl_job.content_extracted = content
                        crawl_job.pages_crawled = 1
                        crawl_job.status = "completed"

                        from app.core.storage import get_storage_path
                        crawl_path = get_storage_path("crawls", f"{crawl_job.id}.md")
                        with open(crawl_path, "w", encoding="utf-8") as f:
                            f.write(content)
                    else:
                        crawl_job.status = "failed"
                        crawl_job.error_message = "Title search not yet implemented"

                    task.status = crawl_job.status
                    await session.commit()
                    return {"status": crawl_job.status}
                except Exception as e:
                    crawl_job.status = "failed"
                    crawl_job.error_message = str(e)
                    task.status = "failed"
                    task.error_message = str(e)
                    await session.commit()
                    return {"error": str(e)}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task(bind=True)
def export_document_task(self, document_id: str, format: str, mode: str, output_path: str):
    """Export document to specified format."""
    async def _run():
        engine, AsyncSessionLocal = _async_session()
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(DocumentSection)
                    .where(DocumentSection.document_id == document_id)
                    .order_by(DocumentSection.section_order)
                )
                sections = result.scalars().all()
                sections_data = [
                    {
                        "section_type": s.section_type,
                        "content_original": s.content_original,
                        "content_translated": s.content_translated,
                    }
                    for s in sections
                ]

                if format == "pdf":
                    await export_pdf(sections_data, output_path, mode)
                elif format == "txt":
                    await export_txt(sections_data, output_path, mode)
                elif format == "md":
                    await export_md(sections_data, output_path, mode)

                return {"status": "completed", "file_path": output_path}
        finally:
            await engine.dispose()

    return asyncio.run(_run())
