"""Pydantic v2 request/response schemas."""
from typing import Literal

from pydantic import BaseModel, Field

RetrievalMethod = Literal["semantic", "hybrid", "hybrid_rerank"]


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str = ""
    role: str = ""

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class DocumentOut(BaseModel):
    id: str
    filename: str
    original_filename: str = ""
    file_type: str = ""
    file_size: int = 0
    department: str = ""
    confidentiality_level: str = "INTERNAL"
    document_version: str = "1.0"
    status: str = "pending"
    error_message: str = ""
    chunk_count: int = 0
    page_count: int = 0
    language: str = "fr"
    created_at: str = ""

    model_config = {"from_attributes": True}


class ChunkOut(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str = ""
    content: str
    page_number: int | None = None
    section_title: str = ""
    paragraph_index: int = 0
    department: str = ""
    confidentiality_level: str = "INTERNAL"
    document_version: str = "1.0"
    chunk_index: int = 0

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    strategy: RetrievalMethod = "hybrid_rerank"
    top_k: int = Field(default=5, ge=1, le=50)


class SearchHit(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str = ""
    content: str
    excerpt: str = ""
    page_number: int | None = None
    section_title: str = ""
    paragraph_index: int = 0
    department: str = ""
    confidentiality_level: str = "INTERNAL"
    document_version: str = "1.0"
    chunk_index: int = 0
    score: float = 0.0
    retrieval_method: str = ""


class SearchResponse(BaseModel):
    query: str
    strategy: str
    results: list[SearchHit]
    response_time_ms: float = 0.0


class SourceOut(BaseModel):
    citation_id: int = 0
    document_name: str = ""
    page: int | None = None
    section: str = ""
    excerpt: str = ""
    chunk_id: str = ""
    document_id: str = ""


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    conversation_id: str | None = None
    strategy: RetrievalMethod = "hybrid_rerank"
    top_k: int = Field(default=5, ge=1, le=20)


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceOut] = []
    retrieval_method: str = "hybrid_rerank"
    response_time_ms: float = 0.0
    conversation_id: str = ""
    generation_mode: str = ""  # groq | ollama | extractive_fallback_no_llm | no_answer
    message_id: str = ""


class ConversationCreate(BaseModel):
    title: str = "New conversation"


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    retrieval_method: str = ""
    response_time_ms: float = 0.0
    citations: list[SourceOut] = []

    model_config = {"from_attributes": True}


class ConversationOut(BaseModel):
    id: str
    title: str = ""
    messages: list[MessageOut] = []

    model_config = {"from_attributes": True}


class ConversationSummary(BaseModel):
    id: str
    title: str = ""
    message_count: int = 0
    created_at: str = ""

    model_config = {"from_attributes": True}


class FeedbackRequest(BaseModel):
    message_id: str
    rating: int = Field(ge=-1, le=1)
    comment: str = ""


class DashboardStats(BaseModel):
    document_count: int = 0
    chunk_count: int = 0
    question_count: int = 0
    avg_response_time_ms: float = 0.0
    by_department: dict[str, int] = {}
    by_status: dict[str, int] = {}
    recent_activity: list[dict] = []
    embedding_model: str = ""
    embedding_backend: str = ""
    llm_provider: str = ""
    vector_store_backend: str = ""


class EvaluationRunRequest(BaseModel):
    dataset_path: str = "data/evaluation/questions.json"
    strategies: list[RetrievalMethod] = ["semantic", "hybrid", "hybrid_rerank"]


class EvaluationRunOut(BaseModel):
    id: str = ""
    metrics: dict = {}
    created_at: str = ""
