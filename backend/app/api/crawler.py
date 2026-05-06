from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Task, CrawlJob, Document
from app.schemas import CrawlerRequest, CrawlerResponse
from app.tasks.celery_app import crawl_content_task

router = APIRouter()


@router.post("/jobs")
async def create_crawl_job(
    request: CrawlerRequest,
    db: AsyncSession = Depends(get_db),
):
    task = Task(
        project_id=request.project_id,
        task_type="crawl",
        status="pending",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    crawl_job = CrawlJob(
        task_id=task.id,
        url=request.url,
        settings_json={
            "use_js_hooks": request.use_js_hooks,
            "hook_script": request.hook_script,
            "auto_translate": request.auto_translate,
            "target_language": request.target_language,
        },
    )
    db.add(crawl_job)
    await db.commit()
    await db.refresh(crawl_job)

    crawl_content_task.delay(str(task.id))

    return {
        "task_id": str(task.id),
        "crawl_job_id": str(crawl_job.id),
        "status": task.status,
    }


@router.get("/jobs/{job_id}")
async def get_crawl_job(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await db.get(CrawlJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    return {
        "id": str(job.id),
        "task_id": str(job.task_id),
        "url": job.url,
        "status": job.status,
        "pages_crawled": job.pages_crawled,
        "pages_total": job.pages_total,
        "document_id": str(job.document_id) if job.document_id else None,
        "error_message": job.error_message,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }
