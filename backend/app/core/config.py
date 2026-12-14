"""Centralised settings (Pydantic v2 / pydantic-settings).

All secrets come from environment variables / .env — never hard-code keys.
Defaults are safe for local development with SQLite + lightweight embeddings.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    debug: bool = True
    secret_key: str = "dev-only-change-me-with-at-least-32-characters"
    access_token_expire_minutes: int = 1440

    database_url: str = "sqlite:///./enterprise_rag.db"

    upload_dir: str = "data/uploads"
    max_upload_mb: int = 10
    chunk_size_tokens: int = 400
    chunk_overlap_tokens: int = 60

    embedding_backend: str = "sentence_transformers"  # sentence_transformers | hashing
    embedding_model: str = "intfloat/multilingual-e5-base"
    embedding_dim: int = 384
    embedding_batch_size: int = 32
    lightweight_mode: bool = False

    vector_store_backend: str = "auto"  # auto | chroma | memory
    chroma_persist_dir: str = "data/chromadb"

    semantic_top_k: int = 20
    bm25_top_k: int = 20
    rrf_k: int = 60
    rerank_candidates: int = 20
    final_top_k: int = 5
    reranker_enabled: bool = True
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_backend: str = "cross_encoder"  # cross_encoder | lexical

    llm_provider: str = "none"  # groq | ollama | none
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    llm_timeout_seconds: float = 60.0

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
