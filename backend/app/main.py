"""FastAPI application entry point."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import (
    collections,
    dictionary,
    kanji,
    practice,
    providers,
    roadmap,
    sentences,
    srs,
    stats,
    tags,
    vocab,
)

app = FastAPI(title="Kotoba Everywhere API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dictionary.router, prefix="/api")
app.include_router(kanji.router, prefix="/api")
app.include_router(vocab.router, prefix="/api")
app.include_router(collections.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(srs.router, prefix="/api")
app.include_router(practice.router, prefix="/api")
app.include_router(roadmap.router, prefix="/api")
app.include_router(sentences.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(providers.router, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
