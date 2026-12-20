"""EDUFLIX AI FastAPI entrypoint."""

import os

# Windows Application Control compatibility: run SQLAlchemy without blocked Cython extensions
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


settings = get_settings()

app = FastAPI(
    title="EDUFLIX AI API",
    description="AI-powered educational research, segmentation, sequencing, and tutoring backend.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "tagline": "One Topic. Every Concept. One Perfect Lesson.",
        "docs": "/docs",
        "status": "running",
    }
