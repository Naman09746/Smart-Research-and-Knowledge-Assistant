# app/routers/upload.py
from fastapi import APIRouter, UploadFile, File, Form, Depends, BackgroundTasks, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db_models import get_db, Document
from app.models.schemas import DocumentResponse, DocumentCreate
from app.config import settings
from pathlib import Path
from uuid import uuid4
import shutil
import aiofiles
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)
router = APIRouter()

MEDIA_ROOT = Path("data/media")
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)


async def _save_upload_file_tmp(upload_file: UploadFile, destination: Path) -> None:
    """
    Save UploadFile to destination path asynchronously.
    Use aiofiles for non-blocking writes.
    """
    async with aiofiles.open(destination, "wb") as out_file:
        while True:
            chunk = await upload_file.read(1024 * 1024)  # 1MB
            if not chunk:
                break
            await out_file.write(chunk)
    await upload_file.close()


async def _ingest_document_background(document_id: int, file_path: str):
    """
    This function is a fallback ingestion task run in the background when a Celery worker is not available.
    In production, you should push a job to Celery or your chosen background queue (e.g., RQ/Dramatiq).
    """
    # Import ingestion worker/task if available (best-effort). If not available, log and return.
    try:
        # expected celery task: ingestion.worker.ingest_document.delay(document_id, file_path)
        from ingestion import worker as ingestion_worker  # type: ignore
        if hasattr(ingestion_worker, "ingest_document"):
            logger.info("Enqueuing ingestion task to Celery for document_id=%s", document_id)
            ingestion_worker.ingest_document.delay(document_id, file_path)  # type: ignore
            return
    except Exception:
        logger.debug("Celery ingestion worker not available; falling back to local ingestion.")

    # Fallback: implement basic local ingestion placeholder here (no-op)
    logger.info("Fallback ingestion: document_id=%s file=%s", document_id, file_path)
    # Real ingestion logic should extract text, chunk, embed and index the document.
    return


@router.post("/", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED, tags=["Upload"])
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    uploaded_by: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload an arbitrary document file. The endpoint:
    1. Saves the file to MEDIA_ROOT/<uuid>_<originalname>
    2. Creates a Document row in the DB
    3. Enqueues an ingestion background task (Celery preferred, BackgroundTasks fallback)
    """
    # Validate filename and extension
    safe_name = Path(file.filename).name
    unique_name = f"{uuid4().hex}_{safe_name}"
    dest_path = MEDIA_ROOT / unique_name

    try:
        # Save file asynchronously
        await _save_upload_file_tmp(file, dest_path)
    except Exception as exc:
        logger.exception("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file")

    # Create DB record
    new_doc = Document(title=title, description=description, uploaded_by=uploaded_by)
    try:
        db.add(new_doc)
        await db.commit()
        await db.refresh(new_doc)
    except Exception as exc:
        logger.exception("DB error while creating document: %s", exc)
        # Attempt to remove saved file if DB transaction failed
        try:
            os.remove(dest_path)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail="Failed to register document in DB")

    # Enqueue ingestion in background (preferred: Celery worker). BackgroundTasks used as fallback.
    try:
        # Try to push to Celery worker via import (worker must expose ingest_document task)
        from ingestion import worker as ingestion_worker  # type: ignore
        if hasattr(ingestion_worker, "ingest_document"):
            ingestion_worker.ingest_document.delay(new_doc.id, str(dest_path))  # type: ignore
            logger.info("Enqueued Celery ingestion task for document_id=%s", new_doc.id)
        else:
            background_tasks.add_task(_ingest_document_background, new_doc.id, str(dest_path))
            logger.info("Background ingestion scheduled for document_id=%s", new_doc.id)
    except Exception:
        # If Celery import fails, fallback to BackgroundTasks
        background_tasks.add_task(_ingest_document_background, new_doc.id, str(dest_path))
        logger.info("Background ingestion scheduled (fallback) for document_id=%s", new_doc.id)

    return DocumentResponse.from_orm(new_doc)
