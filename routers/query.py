"""
Query Router
------------
Handles semantic and hybrid search queries, orchestrating the Reader → Analyzer → Summarizer → Reporter
AI agent pipeline using Hugging Face models for reasoning and response generation.

Includes:
- Input validation
- Retrieval from vector DB
- AI agent orchestration
- Structured, traceable logging
- Graceful error handling
"""

import logging
import asyncio
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, Query as FastAPIQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import QueryRequest, QueryResponse, Citation
from app.models.db_models import get_db
from app.services.retrieval_service import retrieve_documents
from app.agents.orchestrator import Orchestrator
from app.utils.security import sanitize_input

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/query", tags=["Query"])

# Instantiate once (can be dependency-injected later)
orchestrator = Orchestrator()


@router.post("/", response_model=QueryResponse, summary="Query your AI knowledge base")
async def query_endpoint(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db),
    trace_id: str = FastAPIQuery(None, description="Optional trace ID for logging correlation"),
):
    """
    Executes a full AI retrieval + generation pipeline:
    1. Sanitize and validate user input.
    2. Retrieve top-k relevant chunks using hybrid retrieval.
    3. Invoke the multi-agent orchestrator (Reader → Analyzer → Summarizer → Reporter).
    4. Return an AI-generated, evidence-grounded response with citations.
    """
    # ----------------------------------------------------------------------
    # 1. Input validation & sanitization
    # ----------------------------------------------------------------------
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query cannot be empty")

    clean_query = sanitize_input(request.query)
    logger.info(f"[TRACE {trace_id}] New query received: {clean_query[:80]}...")

    # ----------------------------------------------------------------------
    # 2. Document retrieval
    # ----------------------------------------------------------------------
    try:
        retrieved_docs = await asyncio.wait_for(
            retrieve_documents(clean_query, top_k=request.top_k),
            timeout=10.0  # prevents hanging retrievals
        )
        if not retrieved_docs:
            raise HTTPException(status_code=404, detail="No relevant documents found.")
        logger.info(f"[TRACE {trace_id}] Retrieved {len(retrieved_docs)} candidate chunks.")
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Retrieval timed out.")
    except Exception as exc:
        logger.exception(f"[TRACE {trace_id}] Retrieval failed: {exc}")
        raise HTTPException(status_code=500, detail="Internal retrieval error.")

    # ----------------------------------------------------------------------
    # 3. AI Agent Orchestration (Reader → Analyzer → Summarizer → Reporter)
    # ----------------------------------------------------------------------
    try:
        pipeline_result = await asyncio.wait_for(
            orchestrator.run_pipeline(clean_query, retrieved_docs),
            timeout=25.0
        )
        answer = pipeline_result.get("answer", "")
        model_version = pipeline_result.get("model_version", "huggingface/transformers")
        logger.info(f"[TRACE {trace_id}] Pipeline executed successfully.")
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="AI orchestration timed out.")
    except Exception as exc:
        logger.exception(f"[TRACE {trace_id}] Pipeline orchestration failed: {exc}")
        raise HTTPException(status_code=500, detail="AI orchestration failed.")

    # ----------------------------------------------------------------------
    # 4. Structured Citations
    # ----------------------------------------------------------------------
    citations: List[Citation] = []
    for doc in retrieved_docs:
        citations.append(
            Citation(
                chunk_id=int(doc.get("id", -1)),
                score=float(doc.get("score", 0.0)),
                text_snippet=doc.get("text", "")[:400],
            )
        )

    # ----------------------------------------------------------------------
    # 5. Return formatted response
    # ----------------------------------------------------------------------
    return QueryResponse(
        answer=answer.strip(),
        citations=citations,
        model_version=model_version,
        retrieved_chunk_ids=[int(doc.get("id", -1)) for doc in retrieved_docs],
    )
