import asyncio
import json
import logging

import httpx
import pytest

from app import main
from app.export_openapi import OUTPUT
from app.main import app


def test_liveness() -> None:
    async def request() -> httpx.Response:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.get("/api/v1/health/live")

    response = asyncio.run(request())
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_swagger_export_matches_registered_routes() -> None:
    assert json.loads(OUTPUT.read_text(encoding="utf-8")) == app.openapi()


@pytest.mark.parametrize(("status", "level"), [("ok", logging.INFO), ("connection failed", logging.WARNING)])
def test_startup_logs_database_status(
    status: str, level: int, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(main, "check_appwrite", lambda _settings: status)

    async def start() -> None:
        async with app.router.lifespan_context(app):
            pass

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        asyncio.run(start())

    assert ("uvicorn.error", level, f"Appwrite TablesDB: {status}") in caplog.record_tuples
