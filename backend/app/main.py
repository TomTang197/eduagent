from __future__ import annotations

try:
    from fastapi import FastAPI
except ImportError:
    FastAPI = None  # type: ignore[assignment]

from app.core.config import settings


if FastAPI is not None:
    app = FastAPI(title=settings.app_name)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}
else:
    app = None
