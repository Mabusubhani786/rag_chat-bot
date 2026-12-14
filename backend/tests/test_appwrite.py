"""Verify the Appwrite wire contract without using real user tokens or cloud data."""

import json

import httpx
import pytest

from app.core.config import Settings
from app.core.errors import AppError
from app.providers.appwrite import AppwritePlatform
from app.schemas import Actor, Document


def test_auth_and_owner_scoped_rows_use_jwt() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("X-Appwrite-Key") is None
        assert request.headers["X-Appwrite-JWT"] == "session"
        if request.url.path.endswith("/account"):
            return httpx.Response(200, json={"$id": "alice"})
        filters = [json.loads(value) for _, value in request.url.params.multi_items()]
        assert {"method": "equal", "attribute": "owner_id", "values": ["alice"]} in filters
        assert {"method": "equal", "attribute": "status", "values": ["ready"]} in filters
        return httpx.Response(200, json={"rows": []})

    with httpx.Client(base_url="https://appwrite.test/v1", transport=httpx.MockTransport(handler)) as client:
        platform = AppwritePlatform(Settings(_env_file=None), client)
        assert platform.authenticate("session").id == "alice"
        assert platform.list_records(Document, Actor(id="alice", token="session"), status="ready", limit=4) == []


def test_vector_queries_are_filtered_and_expired_sessions_fail() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/account"):
            return httpx.Response(401)
        assert request.method == "POST"
        assert request.url.path == "/v1/vectorsdb/rag-vectors/collections/chunks/documents/query"
        filters = [json.loads(value) for value in json.loads(request.content)["queries"]]
        assert {"method": "equal", "attribute": "metadata.owner_id", "values": ["alice"]} in filters
        assert {"method": "equal", "attribute": "metadata.attempt_id", "values": ["attempt-1"]} in filters
        assert {"method": "vectorCosine", "attribute": "embeddings", "values": [[1.0, 0.0]]} in filters
        return httpx.Response(200, json={"documents": []})

    with httpx.Client(base_url="https://appwrite.test/v1", transport=httpx.MockTransport(handler)) as client:
        platform = AppwritePlatform(Settings(_env_file=None), client)
        with pytest.raises(AppError) as error:
            platform.authenticate("expired")
        assert error.value.status == 401
        assert platform.retrieve(Actor(id="alice", token="session"), [1.0, 0.0], "embedding-v1", ["attempt-1"], 4) == []
