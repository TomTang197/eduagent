from __future__ import annotations

from dataclasses import dataclass
import os


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "EduAgent")
    app_env: str = os.getenv("APP_ENV", "local")
    service_backend: str = os.getenv("EDUAGENT_SERVICE_BACKEND", "memory")
    database_url: str = os.getenv("DATABASE_URL", "postgresql://eduagent:eduagent@localhost:5432/eduagent")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    milvus_uri: str = os.getenv("MILVUS_URI", "http://localhost:19530")
    minio_endpoint: str = os.getenv("MINIO_ENDPOINT", "localhost:9000")
    judge0_url: str = os.getenv("JUDGE0_URL", "http://localhost:2358")
    rag_enabled: bool = _env_bool("RAG_ENABLED", False)
    llm_provider: str = os.getenv("LLM_PROVIDER", "deepseek")
    llm_model: str = os.getenv("LLM_MODEL", "deepseek-chat")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_endpoint: str = os.getenv("LLM_ENDPOINT", "https://api.deepseek.com/chat/completions")
    jwt_secret: str = os.getenv("JWT_SECRET", "local-development-jwt-secret-key!")
    milvus_enabled: bool = _env_bool("MILVUS_ENABLED", False)
    embedding_api_key: str = os.getenv("EMBEDDING_API_KEY", "")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    embedding_endpoint: str = os.getenv("EMBEDDING_ENDPOINT", "https://api.openai.com/v1/embeddings")
    embedding_dimensions: int = int(os.getenv("EMBEDDING_DIMENSIONS", "512"))
    cohere_api_key: str = os.getenv("COHERE_API_KEY", "")


settings = Settings()
