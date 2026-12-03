"""FastAPI application for the wisata search engine backend.

Instantiates the FastAPI app, configures CORS middleware for frontend
communication, manages the Elasticsearch client lifecycle through a lifespan
context, and includes the API router under the /api prefix.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import get_es_client, router

DEFAULT_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://frontend:3000",
]


def get_cors_origins() -> list[str]:
    """Resolve allowed CORS origins.

    Reads the optional CORS_ORIGINS environment variable (comma-separated) and
    falls back to the explicit frontend origins (localhost:3000 variants) when
    it is not set.
    """
    origins_env = os.environ.get("CORS_ORIGINS")
    if origins_env:
        return [origin.strip() for origin in origins_env.split(",") if origin.strip()]
    return list(DEFAULT_CORS_ORIGINS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage the Elasticsearch client lifecycle.

    Elasticsearch connections are opened per request via get_es_client() in the
    route layer, so no persistent client handle is stored here. This keeps the
    application startable in environments without a live Elasticsearch node
    (for example during unit testing).

    On startup the elasticsearch client/server major versions are compared and
    startup fails with an actionable message on a mismatch: a 9.x client
    against an 8.x server makes every search fail with HTTP 500 while health
    and evaluation (file-based) keep working, which is very hard to diagnose
    from the frontend alone.
    """
    mismatch = elasticsearch_client_mismatch()
    if mismatch:
        raise RuntimeError(mismatch)
    yield


def elasticsearch_client_mismatch(
    client_factory=None, client_version=None
) -> Optional[str]:
    """Return an actionable message when the ES client cannot talk to the server.

    Best-effort by design: an unreachable cluster, a missing dependency, or any
    unexpected error yields None so the application still starts and the
    failure surfaces per request instead of blocking the whole service.
    """
    try:
        import elasticsearch

        if client_version is None:
            client_version = elasticsearch.__version__
        if client_factory is None:
            client_factory = get_es_client
        client = client_factory()
        try:
            info = client.info()
        except Exception as exc:
            text = str(exc)
            if "compatible-with" in text or "media_type" in text:
                return (
                    "Elasticsearch client/server incompatible: the installed "
                    f"elasticsearch-py {client_version} sends a "
                    "compatible-with header the server rejects. Run the backend "
                    "from the project virtualenv: .venv/bin/python -m uvicorn "
                    "backend.app.main:app --reload --port 8000"
                )
            return None
        client_major = int(client_version[0])
        server_version = str(info["version"]["number"])
        server_major = int(server_version.split(".")[0])
        if client_major != server_major:
            return (
                f"elasticsearch-py {client_version} targets server "
                f"major {client_major} but the server reports {server_version}. "
                "Run the backend from the project virtualenv: .venv/bin/python "
                "-m uvicorn backend.app.main:app --reload --port 8000"
            )
        return None
    except Exception:
        return None


app = FastAPI(
    title="mesin-pencari-wisata-nusantara",
    description="Indonesian Tourism Vertical Search Engine REST API (Kelompok 10)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/", tags=["root"])
def root() -> dict:
    """Root endpoint with basic service information."""
    return {
        "app": "mesin-pencari-wisata-nusantara",
        "group": "Kelompok 10",
        "docs": "/docs",
    }
