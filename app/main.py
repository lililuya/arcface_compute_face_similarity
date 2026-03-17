from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes.compare import get_similarity_service, router as compare_router
from app.core.config import get_settings
from app.core.logging import configure_logging

logger = logging.getLogger(__name__)
settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.warmup_on_startup:
        logger.info("Warming up ArcFace engine.")
        get_similarity_service().warmup()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Face similarity service built on InsightFace ArcFace. "
        "It compares one generated image against multiple original images, "
        "averages cosine similarity, and renders a visual report."
    ),
    lifespan=lifespan,
)
app.mount(
    settings.output_url_path,
    StaticFiles(directory=str(settings.output_dir)),
    name="outputs",
)
app.include_router(compare_router, prefix=settings.api_prefix)


@app.get("/", tags=["system"])
async def root() -> dict:
    return {
        "service": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/healthz",
        "compare_endpoint": f"{settings.api_prefix}/face-similarity/compare",
    }


@app.get("/healthz", tags=["system"])
async def healthz() -> dict:
    return {"status": "ok"}
