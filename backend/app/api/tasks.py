from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.models import Task
from app.schemas import TaskResponse, PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse)
async def list_tasks(
    project_id: Optional[str] = None,
    task_type: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * page_size
    query = select(Task)
    if project_id:
        query = query.where(Task.project_id == project_id)
    if task_type:
        query = query.where(Task.task_type == task_type)
    if status:
        query = query.where(Task.status == status)

    query = query.order_by(Task.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    count_query = select(func.count()).select_from(Task)
    if project_id:
        count_query = count_query.where(Task.project_id == project_id)
    if task_type:
        count_query = count_query.where(Task.task_type == task_type)
    if status:
        count_query = count_query.where(Task.status == status)
    count_result = await db.execute(count_query)
    total = count_result.scalar()

    return PaginatedResponse(
        items=[TaskResponse.model_validate(t) for t in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}")
async def cancel_task(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status in ["pending", "running"]:
        task.status = "cancelled"
        await db.commit()

    return {"status": task.status}


@router.get("/{task_id}/progress")
async def task_progress(task_id: str, db: AsyncSession = Depends(get_db)):
    """SSE endpoint for real-time progress."""
    from fastapi.responses import StreamingResponse
    import asyncio
    import json

    async def event_generator():
        while True:
            task = await db.get(Task, task_id)
            if not task:
                yield f"event: error\ndata: {json.dumps({'message': 'Task not found'})}\n\n"
                break

            data = {
                "progress_percent": task.progress_percent,
                "current_step": task.current_step,
                "total_steps": task.total_steps,
                "status": task.status,
                "message": task.error_message or f"Step {task.current_step}/{task.total_steps}",
            }
            yield f"event: progress\ndata: {json.dumps(data)}\n\n"

            if task.status in ["completed", "failed", "cancelled"]:
                yield f"event: {task.status}\ndata: {json.dumps(data)}\n\n"
                break

            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )
