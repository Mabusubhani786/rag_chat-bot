"""Exercise the actual Firestore adapter against an isolated emulator project."""

from os import environ
from pathlib import Path
from time import time
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.runtime import open_runtime
from app.main import create_app
from app.modules.ingestion import run_once


@pytest.mark.skipif(not environ.get("FIRESTORE_EMULATOR_HOST"), reason="Requires a local Firestore emulator")
def test_firestore_api_worker_history_and_inbox(tmp_path: Path) -> None:
    jwt = pytest.importorskip("jwt")
    rsa = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.rsa")
    serialization = pytest.importorskip("cryptography.hazmat.primitives.serialization")
    auth = pytest.importorskip("google.auth.credentials")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    project = f"demo-documind-{uuid4().hex[:8]}"
    issuer = "https://test.clerk.accounts.dev"
    origin = "http://localhost:3000"
    settings = Settings(
        _env_file=None,
        local_db=tmp_path / "originals.sqlite3",
        firebase_project_id=project,
        firebase_profiles_enabled=True,
        firebase_collections_enabled=True,
        clerk_issuer=issuer,
        clerk_jwt_key=key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode(),
    )

    def headers(user: str) -> dict[str, str]:
        issued = int(time())
        token = jwt.encode(
            {"iss": issuer, "sub": user, "sid": "sess_test", "azp": origin,
             "exp": issued + 300, "nbf": issued - 1, "iat": issued},
            key, algorithm="RS256",
        )
        return {"Authorization": f"Bearer {token}"}

    def tick() -> None:
        with open_runtime(settings) as runtime:
            run_once(runtime.platform, runtime.models, settings)

    alice, bob = headers("user_alice"), headers("user_bob")
    base = "/api/v1"
    with (
        patch("google.auth.default", return_value=(auth.AnonymousCredentials(), project)),
        TestClient(create_app(settings)) as api,
    ):
        assert api.get(f"{base}/me", headers=alice).status_code == 200
        created = api.post(f"{base}/conversations", json={"title": "Research"}, headers=alice)
        thread = f"{base}/conversations/{created.json()['id']}"
        uploaded = api.post(
            f"{thread}/documents/upload", files={"file": ("example.txt", b"Orchid watering: give 200 milliliters each Friday.")},
            headers=alice,
        )
        assert uploaded.status_code == 202, uploaded.text
        identifier = uploaded.json()["id"]
        tick()
        tick()
        path = f"{base}/documents/{identifier}"
        assert api.get(path, headers=alice).json()["status"] == "ready"
        assert api.get(path + "/content", headers=bob).status_code == 404
        assert api.get(path + "/content", headers=alice).content.startswith(b"Orchid")
        inbox = f"{base}/notifications"
        ready, = api.get(inbox, headers=alice).json()
        assert ready["type"] == "document_ready"
        assert api.get(inbox + "/unread-count", headers=alice).json() == {"count": 1}
        assert api.get(inbox, headers=bob).json() == []
        mark = f"{inbox}/{ready['id']}/read"
        assert api.post(mark, headers=bob).status_code == 404
        read_at = api.post(mark, headers=alice).json()["read_at"]
        assert read_at and api.post(mark, headers=alice).json()["read_at"] == read_at

        assert api.get(thread + "/documents", headers=bob).status_code == 404
        assert api.get(thread + "/documents", headers=alice).json()[0]["id"] == identifier
        audit = api.get(f"{thread}/documents/{identifier}/jobs", headers=alice)
        assert [event["status"] for event in audit.json()] == ["ready", "processing", "queued"]
        body = {"question": "What is the orchid watering amount?", "request_id": "one"}
        first = api.post(thread + "/turns", json=body, headers=alice)
        assert "answer.completed" in first.text, first.text
        assert "200 milliliters" in first.text
        turn, = api.get(thread + "/messages", headers=alice).json()
        assert turn["source_document_ids"] == [identifier]
        assert api.get(thread + "/messages", headers=bob).status_code == 404
        with TestClient(create_app(settings)) as restarted:
            assert restarted.get(f"{base}/turns/{turn['id']}", headers=alice).json() == turn
            assert restarted.delete(thread, headers=alice).status_code == 202
            assert restarted.get(f"{base}/turns/{turn['id']}", headers=alice).status_code == 404
        tick()
        assert api.delete(path, headers=alice).status_code == 202
        tick()
        assert api.get(path, headers=alice).status_code == 404
        assert api.get(inbox + "/unread-count", headers=alice).json() == {"count": 1}
        assert api.post(inbox + "/read-all", headers=alice).status_code == 204
        assert api.get(inbox + "/unread-count", headers=alice).json() == {"count": 0}
