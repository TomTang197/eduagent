from __future__ import annotations

from dataclasses import dataclass
import os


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
    llm_provider: str = os.getenv("LLM_PROVIDER", "deepseek")
    llm_model: str = os.getenv("LLM_MODEL", "deepseek-chat")


settings = Settings()
