"""FastAPI entry point for qivo."""

import logging
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from http.cookiejar import CookieJar, DefaultCookiePolicy
from typing import Literal

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.accounts import AuthError
from app.auth_routes import router as auth_router
from app.core.config import Settings
from app.providers.auth import AppwriteFailure
from app.providers.qivo import check_appwrite

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Log the result of the TablesDB startup check."""
    settings = Settings()
    status = await run_in_threadpool(check_appwrite, settings)
    logger.log(logging.INFO if status == "ok" else logging.WARNING, "Appwrite TablesDB: %s", status)
    application.state.settings = settings
    application.state.auth_attempts = OrderedDict()
    # The shared provider client must never carry an Appwrite cookie between users.
    cookies = CookieJar(policy=DefaultCookiePolicy(allowed_domains=()))
    async with httpx.AsyncClient(timeout=httpx.Timeout(6, connect=3), trust_env=False, cookies=cookies) as client:
        application.state.auth_http = client
        yield


app = FastAPI(title="Qivo API", version="0.1.0", lifespan=lifespan)
app.include_router(auth_router)
auth_origin = Settings().qivo_auth_origin
if auth_origin:
    app.add_middleware(
        CORSMiddleware, allow_origins=[auth_origin], allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"],
    )


@app.exception_handler(AuthError)
async def auth_error(_request: Request, error: AuthError) -> JSONResponse:
    headers = {"Cache-Control": "no-store"}
    if error.status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse({"detail": error.message}, status_code=error.status, headers=headers)


@app.exception_handler(AppwriteFailure)
async def appwrite_error(_request: Request, error: AppwriteFailure) -> JSONResponse:
    logger.warning("Qivo authentication provider returned status %s", error.status)
    status = 429 if error.status == 429 else 503
    return JSONResponse(
        {"detail": "Too many requests" if status == 429 else "Authentication service temporarily unavailable"},
        status_code=status,
        headers={"Cache-Control": "no-store"},
    )


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, error: RequestValidationError) -> JSONResponse:
    issues = [
        {"loc": item["loc"], "msg": "Invalid value", "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse({"detail": issues}, status_code=422)


class LivenessResponse(BaseModel):
    status: Literal["ok"]


@app.get("/api/v1/health/live", tags=["health"], operation_id="getLiveness")
async def liveness() -> LivenessResponse:
    """Report whether the API process is serving requests."""
    return LivenessResponse(status="ok")
