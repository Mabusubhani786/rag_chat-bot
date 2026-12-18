"""FastAPI entry point for qivo."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.providers.qivo import check_appwrite

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Log the result of the TablesDB startup check."""
    settings = Settings()
    status = await run_in_threadpool(check_appwrite, settings)
    logger.log(logging.INFO if status == "ok" else logging.WARNING, "Appwrite TablesDB: %s", status)
    yield


app = FastAPI(title="Qivo API", version="0.1.0", lifespan=lifespan)


class LivenessResponse(BaseModel):
    status: Literal["ok"]


@app.get("/api/v1/health/live", tags=["health"], operation_id="getLiveness")
async def liveness() -> LivenessResponse:
    """Report whether the API process is serving requests."""
    return LivenessResponse(status="ok")
