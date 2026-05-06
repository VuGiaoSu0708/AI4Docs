from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.schemas import SearchResult


async def semantic_search(session: AsyncSession, query_embedding: List[float], document_id: str = None, limit: int = 10) -> List[SearchResult]:
    """Search sections by vector similarity using pgvector."""
    if document_id:
        sql = text("""
            SELECT id, document_id, section_order, content_original, content_translated,
                   embedding <=> :embedding AS distance
            FROM document_sections
            WHERE document_id = :document_id
            ORDER BY embedding <=> :embedding
            LIMIT :limit
        """)
        result = await session.execute(sql, {
            "embedding": query_embedding,
            "document_id": document_id,
            "limit": limit,
        })
    else:
        sql = text("""
            SELECT id, document_id, section_order, content_original, content_translated,
                   embedding <=> :embedding AS distance
            FROM document_sections
            ORDER BY embedding <=> :embedding
            LIMIT :limit
        """)
        result = await session.execute(sql, {
            "embedding": query_embedding,
            "limit": limit,
        })

    rows = result.fetchall()
    results = []
    for row in rows:
        similarity = 1.0 - float(row.distance)  # Convert distance to similarity
        content = row.content_translated or row.content_original or ""
        results.append(SearchResult(
            section_id=str(row.id),
            document_id=str(row.document_id),
            section_order=row.section_order,
            content=content[:500],
            similarity=round(similarity, 4),
        ))

    return results


async def keyword_search(session: AsyncSession, query: str, document_id: str = None, limit: int = 10) -> List[SearchResult]:
    """Full-text search using PostgreSQL tsvector."""
    if document_id:
        sql = text("""
            SELECT id, document_id, section_order, content_original, content_translated,
                   ts_rank(search_vector, plainto_tsquery('simple', :query)) AS rank
            FROM document_sections
            WHERE search_vector @@ plainto_tsquery('simple', :query)
              AND document_id = :document_id
            ORDER BY rank DESC
            LIMIT :limit
        """)
        result = await session.execute(sql, {
            "query": query,
            "document_id": document_id,
            "limit": limit,
        })
    else:
        sql = text("""
            SELECT id, document_id, section_order, content_original, content_translated,
                   ts_rank(search_vector, plainto_tsquery('simple', :query)) AS rank
            FROM document_sections
            WHERE search_vector @@ plainto_tsquery('simple', :query)
            ORDER BY rank DESC
            LIMIT :limit
        """)
        result = await session.execute(sql, {
            "query": query,
            "limit": limit,
        })

    rows = result.fetchall()
    results = []
    for row in rows:
        content = row.content_translated or row.content_original or ""
        results.append(SearchResult(
            section_id=str(row.id),
            document_id=str(row.document_id),
            section_order=row.section_order,
            content=content[:500],
            rank=round(float(row.rank), 4),
        ))

    return results
