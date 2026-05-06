from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database import get_db
from app.models import WorkerNode
from app.schemas import WorkerNodeResponse, WorkerNodeUpdate

router = APIRouter()


@router.get("", response_model=List[WorkerNodeResponse])
async def list_workers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WorkerNode).order_by(WorkerNode.name))
    return result.scalars().all()


@router.patch("/{worker_id}/toggle", response_model=WorkerNodeResponse)
async def toggle_worker(worker_id: str, db: AsyncSession = Depends(get_db)):
    worker = await db.get(WorkerNode, worker_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    worker.is_active = not worker.is_active
    await db.commit()
    await db.refresh(worker)
    return worker


@router.put("/{worker_id}", response_model=WorkerNodeResponse)
async def update_worker(
    worker_id: str,
    payload: WorkerNodeUpdate,
    db: AsyncSession = Depends(get_db),
):
    worker = await db.get(WorkerNode, worker_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    if payload.is_active is not None:
        worker.is_active = payload.is_active
    if payload.concurrency is not None:
        worker.concurrency = payload.concurrency
    await db.commit()
    await db.refresh(worker)
    return worker
