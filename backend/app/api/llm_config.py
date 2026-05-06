from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
import os

from app.database import get_db
from app.models import LLMConfig
from app.schemas import LLMConfigCreate, LLMConfigUpdate, LLMConfigResponse, TestLLMResponse
from app.core.llm_router import LLMClient

router = APIRouter()


OLLAMA_BASE_URL = os.getenv("DEFAULT_HIGH_LLM_URL", "http://host.docker.internal:11434/v1").replace("/v1", "")


@router.get("/ollama-models")
async def list_ollama_models():
    """Fetch available models from the Ollama host."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            response.raise_for_status()
            data = response.json()
            models = data.get("models", [])
            return {
                "models": [
                    {
                        "name": m.get("name"),
                        "model": m.get("model"),
                        "size": m.get("size"),
                        "parameter_size": m.get("details", {}).get("parameter_size"),
                        "quantization_level": m.get("details", {}).get("quantization_level"),
                        "family": m.get("details", {}).get("family"),
                    }
                    for m in models
                ]
            }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Cannot reach Ollama: {str(e)}")


@router.get("", response_model=list)
async def list_llm_configs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LLMConfig).order_by(LLMConfig.rank, LLMConfig.name))
    items = result.scalars().all()
    return [LLMConfigResponse.model_validate(c) for c in items]


@router.post("", response_model=LLMConfigResponse, status_code=201)
async def create_llm_config(data: LLMConfigCreate, db: AsyncSession = Depends(get_db)):
    config = LLMConfig(**data.model_dump())
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return LLMConfigResponse.model_validate(config)


@router.get("/{config_id}", response_model=LLMConfigResponse)
async def get_llm_config(config_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")
    return LLMConfigResponse.model_validate(config)


@router.put("/{config_id}", response_model=LLMConfigResponse)
async def update_llm_config(config_id: str, data: LLMConfigUpdate, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(config, field, value)

    await db.commit()
    await db.refresh(config)
    return LLMConfigResponse.model_validate(config)


@router.delete("/{config_id}", status_code=204)
async def delete_llm_config(config_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")

    # Check if it's the last config
    result = await db.execute(select(LLMConfig))
    total = len(result.scalars().all())
    if total <= 1:
        raise HTTPException(status_code=400, detail="Cannot delete the last LLM config")

    await db.delete(config)
    await db.commit()
    return None


@router.post("/{config_id}/test", response_model=TestLLMResponse)
async def test_llm_config(config_id: str, db: AsyncSession = Depends(get_db)):
    config = await db.get(LLMConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")

    client = LLMClient(config)
    result = await client.test_connection()
    return TestLLMResponse(**result)
