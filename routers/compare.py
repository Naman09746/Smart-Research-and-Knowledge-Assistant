# app/routers/compare.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db_models import get_db, Document, Chunk
from app.models.schemas import DocumentResponse
from typing import List, Dict, Any
import logging
import re

logger = logging.getLogger(__name__)
router = APIRouter()


async def _fetch_document_text(session: AsyncSession, document_id: int) -> str:
    """
    Fetch concatenated chunk text for a document_id. If no chunks exist, return document.description.
    """
    # Try to fetch chunks first
    result = await session.execute(
        Chunk.__table__.select().where(Chunk.document_id == document_id).order_by(Chunk.id)
    )
    rows = result.fetchall()
    if rows:
        return "\n\n".join([r.text for r in rows])
    # Fallback to document description
    doc = await session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
    return doc.description or doc.title or ""


def _token_set(text: str) -> set:
    text = text.lower()
    tokens = re.findall(r"\w+", text)
    return set(tokens)


@router.post("/", tags=["Compare"])
async def compare_documents(
    doc_a: int,
    doc_b: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Compare two documents by ID and return a compact comparison report.

    This is a lightweight, deterministic comparison useful for demos and small-scale analysis.
    For deeper semantic comparisons, call an LLM reranker/summarizer pipeline (Orchestrator).
    """
    # Validate IDs
    if doc_a == doc_b:
        raise HTTPException(status_code=400, detail="Please provide two different document IDs")

    # Fetch text for both documents
    try:
        text_a = await _fetch_document_text(db, doc_a)
        text_b = await _fetch_document_text(db, doc_b)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to fetch document text: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to fetch document text")

    # Compute simple token Jaccard similarity and overlap
    tokens_a = _token_set(text_a)
    tokens_b = _token_set(text_b)
    if not tokens_a or not tokens_b:
        similarity = 0.0
    else:
        intersection = tokens_a.intersection(tokens_b)
        union = tokens_a.union(tokens_b)
        similarity = len(intersection) / len(union) if union else 0.0

    # Top overlap tokens
    overlap_sample = list(sorted(intersection))[:30]

    report: Dict[str, Any] = {
        "doc_a": doc_a,
        "doc_b": doc_b,
        "jaccard_similarity": round(similarity, 4),
        "overlap_sample": overlap_sample,
        "len_tokens_a": len(tokens_a),
        "len_tokens_b": len(tokens_b),
    }

    return report
