"""FinTrust investigation API entry point.

Phase 2 scope: JWT auth, RBAC, validation, SQLite persistence,
hash-chained audit. Investigation runtimes and the review (human-gate)
endpoint arrive in later phases.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, cases, review
from app.core.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="FinTrust Fraud Investigation API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(cases.router)
app.include_router(review.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
