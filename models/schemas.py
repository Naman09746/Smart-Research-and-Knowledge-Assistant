# app/models/schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

# Pydantic v2 configuration for ORM-mode (from_attributes)
ModelConfig = {"from_attributes": True}


# ------------ Document / Chunk DTOs ------------
class DocumentCreate(BaseModel):
    title: str = Field(..., max_length=512)
    description: Optional[str] = None
    uploaded_by: Optional[str] = None

    model_config = ModelConfig


class DocumentResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    uploaded_by: Optional[str]
    created_at: datetime

    model_config = ModelConfig


class ChunkCreate(BaseModel):
    document_id: int
    text: str
    content_hash: str
    embedding_version: str
    embedding_meta: Optional[dict] = None

    model_config = ModelConfig


class ChunkResponse(BaseModel):
    id: int
    document_id: int
    text: str
    content_hash: str
    embedding_version: str
    embedding_meta: Optional[dict]
    created_at: datetime

    model_config = ModelConfig


# ------------ Query / Response DTOs ------------
class QueryRequest(BaseModel):
    query: str
    top_k: int = 5

    model_config = ModelConfig


class Citation(BaseModel):
    chunk_id: int
    score: float
    text_snippet: Optional[str] = None

    model_config = ModelConfig


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    model_version: str
    retrieved_chunk_ids: List[int]

    model_config = ModelConfig


# ------------ Auth DTOs ------------
class UserCredentials(BaseModel):
    username: str
    password: str

    model_config = ModelConfig


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = ModelConfig
