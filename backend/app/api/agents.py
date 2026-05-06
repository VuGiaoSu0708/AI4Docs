from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import openai

from app.database import get_db
from app.models import Document, DocumentSection, Highlight
from app.schemas import (
    AgentResearchRequest,
    AgentAskRequest,
    SearchRequest,
    SearchResult,
    HighlightResponse,
)
from app.core.llm_router import LLMRouter
from app.core.crawler_client import Crawl4AIClient
from app.core.agents import research_agent, summarize_agent, formula_agent, ask_agent
from app.core.search.semantic_search import semantic_search, keyword_search

router = APIRouter()


@router.post("/research")
async def research(
    request: AgentResearchRequest,
    db: AsyncSession = Depends(get_db),
):
    router = LLMRouter()
    llm_client = await router.get_by_rank("high")
    crawler = Crawl4AIClient()

    context = request.context or ""
    result = await research_agent(request.selected_text, context, llm_client, crawler)

    highlight = Highlight(
        document_id=request.document_id,
        section_id=request.section_id,
        selected_text=request.selected_text,
        action_type="research",
        agent_results_json=result,
    )
    db.add(highlight)
    await db.commit()
    await db.refresh(highlight)

    return HighlightResponse.model_validate(highlight)


@router.post("/summarize")
async def summarize(
    request: AgentResearchRequest,
    db: AsyncSession = Depends(get_db),
):
    router = LLMRouter()
    llm_client = await router.get_by_rank("medium")

    context = request.context or ""
    result = await summarize_agent(request.selected_text, context, llm_client)

    highlight = Highlight(
        document_id=request.document_id,
        section_id=request.section_id,
        selected_text=request.selected_text,
        action_type="summarize",
        agent_results_json=result,
    )
    db.add(highlight)
    await db.commit()
    await db.refresh(highlight)

    return HighlightResponse.model_validate(highlight)


@router.post("/formula")
async def explain_formula(
    request: AgentResearchRequest,
    db: AsyncSession = Depends(get_db),
):
    router = LLMRouter()
    llm_client = await router.get_by_rank("high")

    # Get LaTeX from section if available
    latex = None
    if request.section_id:
        section = await db.get(DocumentSection, request.section_id)
        if section:
            latex = section.latex

    result = await formula_agent(request.selected_text, latex or "", llm_client)

    highlight = Highlight(
        document_id=request.document_id,
        section_id=request.section_id,
        selected_text=request.selected_text,
        action_type="formula",
        agent_results_json=result,
    )
    db.add(highlight)
    await db.commit()
    await db.refresh(highlight)

    return HighlightResponse.model_validate(highlight)


@router.post("/ask")
async def ask_question(
    request: AgentAskRequest,
    db: AsyncSession = Depends(get_db),
):
    router = LLMRouter()
    llm_client = await router.get_by_rank("medium")

    context = request.context or ""
    result = await ask_agent(request.selected_text, request.question, context, llm_client)

    highlight = Highlight(
        document_id=request.document_id,
        section_id=request.section_id,
        selected_text=request.selected_text,
        action_type="ask",
        agent_results_json=result,
    )
    db.add(highlight)
    await db.commit()
    await db.refresh(highlight)

    return HighlightResponse.model_validate(highlight)


@router.post("/search/semantic")
async def search_semantic(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    router = LLMRouter()
    llm_client = await router.get_by_rank("low")

    # Generate embedding using LLM (simplified - in production use dedicated embedding model)
    # For now, we'll use a placeholder approach since we don't have an embedding model configured
    # In real implementation: embedding = await embedding_model.encode(request.query)
    # Placeholder: use keyword search as fallback
    results = await keyword_search(db, request.query, request.document_id, request.limit)
    return {"results": results}


@router.post("/search/keyword")
async def search_keyword(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    results = await keyword_search(db, request.query, request.document_id, request.limit)
    return {"results": results}


@router.get("/highlights/{document_id}")
async def list_highlights(document_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Highlight).where(Highlight.document_id == document_id).order_by(Highlight.created_at.desc())
    )
    items = result.scalars().all()
    return [HighlightResponse.model_validate(h) for h in items]


@router.delete("/highlights/{highlight_id}", status_code=204)
async def delete_highlight(highlight_id: str, db: AsyncSession = Depends(get_db)):
    highlight = await db.get(Highlight, highlight_id)
    if not highlight:
        raise HTTPException(status_code=404, detail="Highlight not found")
    await db.delete(highlight)
    await db.commit()
    return None
