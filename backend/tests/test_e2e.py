"""End-to-end FastAPI tests using durable SQLite and the real ingestion worker."""

import json
from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from typing import Any, Protocol
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import AppError
from app.core.runtime import open_runtime
from app.main import create_app
from app.modules.documents import apply_revision, revise
from app.modules.ingestion import run_once
from app.providers.contracts import Quote, QuoteSelection
from app.providers.local import LocalModels, LocalPlatform
from app.schemas import Actor, Document

ALICE_TOKEN = "dev-alice-token-with-32-characters"
BOB_TOKEN = "dev-bob-token-with-32-characters"
ALICE = {"Authorization": f"Bearer {ALICE_TOKEN}"}
BOB = {"Authorization": f"Bearer {BOB_TOKEN}"}
QUESTION = "What are the orchid watering instructions?"
NOTE = b"Orchid watering instructions: give each orchid 200 milliliters of water every Friday."


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        local_db=tmp_path / "test.sqlite3",
        local_tokens={"alice": SecretStr(ALICE_TOKEN), "bob": SecretStr(BOB_TOKEN)},
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as http:
        yield http


def upload(client: TestClient, name: str, body: bytes, auth: dict[str, str] = ALICE) -> str:
    response = client.post("/api/v1/documents/upload", files={"file": (name, body)}, headers=auth)
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "queued"
    return str(response.json()["id"])


def worker(settings: Settings) -> None:
    """Run one queue pass from a fresh process-equivalent runtime."""
    with open_runtime(settings) as runtime:
        assert run_once(runtime.platform, runtime.models, settings) > 0


def conversation(client: TestClient, auth: dict[str, str] = ALICE) -> str:
    response = client.post("/api/v1/conversations", json={"title": "Research"}, headers=auth)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


class HttpResponse(Protocol):
    @property
    def status_code(self) -> int: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    @property
    def text(self) -> str: ...


def events(response: HttpResponse) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    result: dict[str, Any] = {}
    for block in response.text.replace("\r\n", "\n").split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "event" in fields and "data" in fields:
            result[fields["event"]] = json.loads(fields["data"])
    return result


def submit(http: TestClient, identifier: str, body: Mapping[str, object], auth: dict[str, str] = ALICE) -> HttpResponse:
    return http.post(f"/api/v1/conversations/{identifier}/turns", json=body, headers=auth)


def test_upload_cite_recover_and_delete(client: TestClient, settings: Settings) -> None:
    assert client.get("/api/v1/health/ready").status_code == 200
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers=ALICE).json() == {"id": "alice"}

    document_id = upload(client, "../orchid.txt", NOTE)
    assert client.post("/api/v1/documents", json={"file_id": document_id}, headers=ALICE).json()["id"] == document_id
    worker(settings)
    path = f"/api/v1/documents/{document_id}"
    ready = client.get(path, headers=ALICE).json()
    assert ready["status"] == "ready"
    assert ready["filename"] == "orchid.txt"
    assert "owner_id" not in ready
    assert {job["status"] for job in client.get(path + "/jobs", headers=ALICE).json()} == {
        "queued",
        "processing",
        "ready",
    }
    original = client.get(path + "/content", headers=ALICE)
    assert original.content == NOTE
    assert "attachment" in original.headers["content-disposition"]

    chat_id = conversation(client)
    payload = {"question": QUESTION, "request_id": "question-1", "document_ids": [document_id]}
    received = events(submit(client, chat_id, payload))
    answer = received["answer.completed"]
    assert received["turn.accepted"]["turn_id"] == answer["id"]
    assert "200 milliliters" in answer["answer"]
    assert "owner_id" not in answer
    citation = answer["citations"][0]
    assert citation["document_id"] == document_id
    assert citation["quote"] in NOTE.decode()

    with TestClient(create_app(settings)) as restarted:
        turns = f"/api/v1/conversations/{chat_id}/messages"
        assert restarted.get(turns, headers=ALICE).json() == [answer]
        assert events(submit(restarted, chat_id, payload))["answer.completed"] == answer
        conflict = events(submit(restarted, chat_id, {**payload, "question": "A different question"}))
        assert conflict["turn.failed"]["code"] == "idempotency_conflict"
        cite_url = f"/api/v1/turns/{answer['id']}/citations/{citation['chunk_id']}"
        assert restarted.get(cite_url, headers=ALICE).json() == citation
        assert restarted.get(cite_url, headers=BOB).status_code == 404
        assert restarted.delete(path, headers=ALICE).status_code == 202
        assert restarted.delete(path, headers=ALICE).status_code == 202
        assert restarted.get(path + "/content", headers=ALICE).status_code == 404
        assert restarted.get(cite_url, headers=ALICE).status_code == 404
        assert restarted.get(turns, headers=ALICE).json()[0]["citations"] == []
        assert events(submit(restarted, chat_id, {"question": QUESTION}))["answer.completed"]["abstained"]
        worker(settings)
        assert restarted.get(path, headers=ALICE).status_code == 404
        with LocalPlatform(settings).connect() as db:
            assert db.execute("SELECT count(*) FROM passages").fetchone() == (0,)
            assert db.execute("SELECT count(*) FROM files").fetchone() == (0,)


def test_owner_isolation_and_invalid_file_retry(client: TestClient, settings: Settings) -> None:
    document_id = upload(client, "orchids.txt", NOTE)
    failed_id = upload(client, "invalid.pdf", b"not a PDF")
    worker(settings)
    failed = f"/api/v1/documents/{failed_id}"
    assert client.get(failed, headers=ALICE).json()["status"] == "failed"
    assert client.post(failed + "/retry", headers=ALICE).status_code == 202
    worker(settings)
    assert client.get(failed, headers=ALICE).json()["status"] == "failed"
    assert len(client.get(failed + "/jobs", headers=ALICE).json()) == 6
    assert (
        client.post("/api/v1/documents/upload", files={"file": ("script.exe", b"data")}, headers=ALICE).status_code
        == 415
    )

    owned = f"/api/v1/documents/{document_id}"
    for suffix in ("", "/jobs", "/content"):
        assert client.get(owned + suffix, headers=BOB).status_code == 404
    assert client.post(owned + "/retry", headers=BOB).status_code == 404
    assert client.delete(owned, headers=BOB).status_code == 404
    assert client.get("/api/v1/documents", headers=BOB).json() == []
    assert client.post("/api/v1/documents", json={"file_id": document_id}, headers=BOB).status_code == 404
    alice_chat = conversation(client)
    for suffix in ("", "/messages"):
        assert client.get(f"/api/v1/conversations/{alice_chat}{suffix}", headers=BOB).status_code == 404
    assert submit(client, alice_chat, {"question": QUESTION}, BOB).status_code == 404
    bob_chat = conversation(client, BOB)
    denied = events(submit(client, bob_chat, {"question": QUESTION, "document_ids": [document_id]}, BOB))
    assert denied["turn.failed"]["code"] == "not_found"
    assert events(submit(client, bob_chat, {"question": QUESTION}, BOB))["answer.completed"]["abstained"]


def test_invalid_quotes_abstain_and_provider_failure_is_retryable(client: TestClient, settings: Settings) -> None:
    upload(client, "orchid.txt", NOTE)
    worker(settings)
    chat_id = conversation(client)
    with patch.object(LocalModels, "select", return_value=QuoteSelection(quotes=[Quote(source=1, text="invented")])):
        rejected = events(submit(client, chat_id, {"question": QUESTION}))
    assert rejected["answer.completed"]["abstained"]
    payload = {"question": QUESTION, "request_id": "provider-failure"}
    with patch.object(LocalModels, "select", side_effect=AppError(503, "unavailable", "Provider unavailable.")):
        failure = events(submit(client, chat_id, payload))
    assert failure["turn.failed"]["code"] == "unavailable"
    assert client.get(f"/api/v1/turns/{failure['turn.accepted']['turn_id']}", headers=ALICE).status_code == 404
    assert not events(submit(client, chat_id, payload))["answer.completed"]["abstained"]


def test_one_worker_can_claim_a_document_revision(client: TestClient, settings: Settings) -> None:
    document_id = upload(client, "orchid.txt", NOTE)
    owner = Actor(id="alice", token=ALICE_TOKEN)
    barrier = Barrier(2)
    with open_runtime(settings) as runtime:
        document = runtime.platform.get(Document, owner, document_id)
        assert document is not None
        candidate = revise(document, "processing", due=9_999_999_999)

        def claim() -> bool:
            barrier.wait(timeout=5)
            return apply_revision(runtime.platform, candidate)

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(claim)
            second = pool.submit(claim)
            assert sorted([first.result(), second.result()]) == [False, True]

    # A cancelled or superseded worker may not publish its stale Ready revision.
    assert client.delete(f"/api/v1/documents/{document_id}", headers=ALICE).status_code == 202
    with open_runtime(settings) as runtime:
        assert not apply_revision(runtime.platform, revise(candidate, "ready", due=0))


def test_docx_and_pdf_ingest_with_source_locations(client: TestClient, settings: Settings) -> None:
    from io import BytesIO

    from docx import Document as WordDocument
    from pypdf import PdfWriter
    from pypdf.generic import ContentStream, DecodedStreamObject, DictionaryObject, NameObject

    word_buffer = BytesIO()
    word_document = WordDocument()
    word_document.add_paragraph("The beehive inspection is scheduled for Tuesday.")
    word_document.save(word_buffer)

    pdf_buffer = BytesIO()
    pdf = PdfWriter()
    pdf.add_blank_page(width=200, height=200)
    page = pdf.add_blank_page(width=200, height=200)
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {
                    NameObject("/F1"): DictionaryObject(
                        {
                            NameObject("/Type"): NameObject("/Font"),
                            NameObject("/Subtype"): NameObject("/Type1"),
                            NameObject("/BaseFont"): NameObject("/Helvetica"),
                        }
                    ),
                }
            ),
        }
    )
    contents = DecodedStreamObject()
    contents.set_data(b"BT /F1 10 Tf 20 100 Td (The lighthouse inspection is scheduled for Thursday.) Tj ET")
    page.replace_contents(ContentStream(contents, pdf))
    pdf.write(pdf_buffer)

    word_id = upload(client, "bees.docx", word_buffer.getvalue())
    pdf_id = upload(client, "lighthouse.pdf", pdf_buffer.getvalue())
    worker(settings)

    identifier = conversation(client)
    for document_id, subject, day, page_number in (
        (word_id, "beehive", "Tuesday", None),
        (pdf_id, "lighthouse", "Thursday", 2),
    ):
        result = events(
            submit(
                client,
                identifier,
                {
                    "question": f"When is the {subject} inspection scheduled?",
                    "document_ids": [document_id],
                },
            )
        )["answer.completed"]
        assert day in result["answer"]
        assert result["citations"][0]["page"] == page_number


def test_request_limits_and_ownership_fields(client: TestClient, settings: Settings) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("large.txt", b"x" * (settings.max_upload_bytes + 65_537))},
        headers=ALICE,
    )
    assert response.status_code == 413
    response = client.post("/api/v1/conversations", json={"title": "Test", "owner_id": "bob"}, headers=ALICE)
    assert response.status_code == 422
    assert "bob" not in response.text
    assert response.headers["X-Request-ID"] == response.json()["request_id"]


def test_upload_at_50_mib_and_reject_one_byte_over(client: TestClient, settings: Settings) -> None:
    limit = 50 * 1024 * 1024
    assert settings.max_upload_bytes == limit
    content = NOTE.ljust(limit, b" ")
    identifier = upload(client, "large.txt", content)

    rejected = client.post(
        "/api/v1/documents/upload", files={"file": ("oversize.txt", content + b" ")}, headers=ALICE
    )
    assert rejected.status_code == 413

    worker(settings)
    document = client.get(f"/api/v1/documents/{identifier}", headers=ALICE).json()
    assert document["status"] == "ready"
    assert document["size"] == limit


def test_chat_attachment_scope_transcript_and_audit_survive_restart(client: TestClient, settings: Settings) -> None:
    chat_id, other_id = conversation(client), conversation(client)
    path = f"/api/v1/conversations/{chat_id}/documents"
    file = {"file": ("orchids.txt", NOTE)}
    assert client.post(path + "/upload", files=file, headers=BOB).status_code == 404
    uploaded = client.post(path + "/upload", files=file, headers=ALICE)
    assert uploaded.status_code == 202
    document_id = uploaded.json()["id"]
    payload = {"question": QUESTION, "request_id": "after-ingestion"}
    assert events(submit(client, chat_id, payload))["turn.failed"]["code"] == "attachments_unavailable"
    worker(settings)
    assert events(submit(client, other_id, payload))["answer.completed"]["abstained"]
    foreign = events(submit(client, other_id, {**payload, "request_id": "foreign", "document_ids": [document_id]}))
    assert foreign["turn.failed"]["code"] == "not_found"
    answer = events(submit(client, chat_id, payload))["answer.completed"]
    assert answer["source_document_ids"] == [document_id]
    assert "200 milliliters" in answer["answer"]

    audit_path = f"{path}/{document_id}/jobs"
    with TestClient(create_app(settings)) as restarted:
        attachments = restarted.get(path, headers=ALICE).json()
        assert [(item["id"], item["status"]) for item in attachments] == [(document_id, "ready")]
        assert restarted.get(f"/api/v1/conversations/{chat_id}/messages", headers=ALICE).json() == [answer]
        assert restarted.get(path, headers=BOB).status_code == 404
        assert restarted.get(audit_path, headers=BOB).status_code == 404
        assert restarted.get(f"/api/v1/conversations/{other_id}/documents/{document_id}/jobs", headers=ALICE).status_code == 404
        assert [event["status"] for event in restarted.get(audit_path, headers=ALICE).json()] == [
            "ready", "processing", "queued",
        ]
        assert restarted.delete(f"/api/v1/documents/{document_id}", headers=ALICE).status_code == 202
        worker(settings)
        assert restarted.get(path, headers=ALICE).json()[0]["status"] == "deleted"
        assert restarted.get(audit_path, headers=ALICE).json()[0]["status"] == "deleted"
        saved, = restarted.get(f"/api/v1/conversations/{chat_id}/messages", headers=ALICE).json()
        assert saved["question"] == QUESTION and saved["citations"] == []
        assert saved["source_document_ids"] == [document_id]


def test_inbox_lifecycle_deduplication_and_ownership(client: TestClient, settings: Settings) -> None:
    document_id = upload(client, "private-filename.txt", NOTE)
    worker(settings)
    with open_runtime(settings) as runtime:
        assert run_once(runtime.platform, runtime.models, settings) == 0
    path = "/api/v1/notifications"
    response = client.get(path, headers=ALICE)
    assert response.status_code == 200
    ready, = response.json()
    assert ready["type"] == "document_ready"
    assert ready["resource_id"] == document_id
    assert "private-filename" not in response.text
    assert "200 milliliters" not in response.text
    assert client.get(path, headers=BOB).json() == []
    assert client.get(path + "/unread-count", headers=ALICE).json() == {"count": 1}
    mark = f"{path}/{ready['id']}/read"
    assert client.post(mark, headers=BOB).status_code == 404
    read_at = client.post(mark, headers=ALICE).json()["read_at"]
    assert read_at
    assert client.post(mark, headers=ALICE).json()["read_at"] == read_at
    assert client.delete(f"/api/v1/documents/{document_id}", headers=ALICE).status_code == 202
    worker(settings)
    assert client.get(path + "/unread-count", headers=ALICE).json() == {"count": 1}
    assert client.get(path + "?limit=1", headers=ALICE).json()[0]["type"] == "document_deleted"
    assert client.post(path + "/read-all", headers=ALICE).status_code == 204
    assert client.get(path + "/unread-count", headers=ALICE).json() == {"count": 0}


def test_conversation_deletion_blocks_inflight_turn(client: TestClient, settings: Settings) -> None:
    upload(client, "orchid.txt", NOTE)
    worker(settings)
    chat_id = conversation(client)
    path = f"/api/v1/conversations/{chat_id}"
    committed = events(submit(client, chat_id, {"question": QUESTION}))["answer.completed"]
    assert client.delete(path, headers=BOB).status_code == 404
    select = LocalModels().select

    def delete_before_commit(*args: Any) -> QuoteSelection:
        with TestClient(create_app(settings)) as other:
            assert other.delete(path, headers=ALICE).status_code == 202
        return select(*args)

    with patch.object(LocalModels, "select", side_effect=delete_before_commit):
        pending = events(submit(client, chat_id, {"question": QUESTION, "request_id": "pending"}))
    assert pending["turn.failed"]["code"] == "not_found"
    assert client.get(path + "/messages", headers=ALICE).status_code == 404
    assert client.get(f"/api/v1/turns/{committed['id']}", headers=ALICE).status_code == 404
    with LocalPlatform(settings).connect() as db:
        assert db.execute("SELECT count(*) FROM records WHERE kind='messages'").fetchone() == (0,)


def test_scanner_outage_and_incomplete_index_recover(client: TestClient, settings: Settings) -> None:
    from subprocess import CompletedProcess, TimeoutExpired
    from time import time

    document_id = upload(client, "orchid.txt", NOTE)
    path = f"/api/v1/documents/{document_id}"
    scanner = settings.model_copy(update={"clamdscan": "test-scanner"})
    owner = Actor(id="alice", token=ALICE_TOKEN)

    def make_due() -> None:
        with open_runtime(settings) as runtime:
            document = runtime.platform.get(Document, owner, document_id)
            assert document is not None
            assert apply_revision(runtime.platform, revise(document, "queued", due=int(time()) - 1))

    with patch("app.modules.ingestion.subprocess.run", side_effect=TimeoutExpired("test-scanner", 1)):
        worker(scanner)
    queued = client.get(path, headers=ALICE).json()
    assert queued["status"] == "queued"
    assert "scanning is unavailable" in queued["error"]
    assert client.get(path + "/content", headers=ALICE).status_code == 404
    make_due()
    with patch.object(LocalPlatform, "index", return_value=None):
        worker(settings)
    assert client.get(path, headers=ALICE).json()["status"] == "queued"
    make_due()
    worker(settings)
    assert client.get(path, headers=ALICE).json()["status"] == "ready"

    rejected = upload(client, "rejected.txt", NOTE)
    with patch("app.modules.ingestion.subprocess.run", return_value=CompletedProcess("test-scanner", 1)):
        worker(scanner)
    assert client.get(f"/api/v1/documents/{rejected}", headers=ALICE).json()["status"] == "failed"


def test_expired_lease_recovers_and_stale_worker_cannot_write(client: TestClient, settings: Settings) -> None:
    from time import time

    from app.modules.ingestion import prepare_passages

    document_id = upload(client, "orchid.txt", NOTE)
    actor = Actor(id="alice", token=ALICE_TOKEN)
    with open_runtime(settings) as runtime:
        document = runtime.platform.get(Document, actor, document_id)
        assert document is not None
        expired = revise(document, "processing", due=int(time()) - 1, attempts=1, attempt_id="expired-attempt")
        assert apply_revision(runtime.platform, expired)
        passages = prepare_passages(expired, "expired-attempt", runtime.models.embedding_model, [(None, NOTE.decode())], 5)
        with pytest.raises(AppError):
            runtime.platform.index(passages, runtime.models.embed([passage.text for passage in passages]))
    worker(settings)
    assert client.get(f"/api/v1/documents/{document_id}", headers=ALICE).json()["status"] == "ready"
    with LocalPlatform(settings).connect() as db:
        assert db.execute("SELECT count(*) FROM passages WHERE attempt_id='expired-attempt'").fetchone() == (0,)


def test_websocket_hints_require_origin_and_respect_ownership(settings: Settings) -> None:
    from starlette.websockets import WebSocketDisconnect

    origin = {"Origin": "http://localhost:3000"}
    config = settings.model_copy(update={"realtime_poll_seconds": 0.1})
    with TestClient(create_app(config)) as http:
        with (
            pytest.raises(WebSocketDisconnect),
            http.websocket_connect("/api/v1/events", headers={"Origin": "https://other.example"}),
        ):
            pytest.fail("Accepted an untrusted origin")
        with http.websocket_connect("/api/v1/events", headers=origin) as denied:
            denied.send_text("invalid")
            with pytest.raises(WebSocketDisconnect) as error:
                denied.receive_json()
            assert error.value.code == 1008
        with (
            http.websocket_connect("/api/v1/events", headers=origin) as alice,
            http.websocket_connect("/api/v1/events", headers=origin) as bob,
        ):
            alice.send_text(ALICE_TOKEN)
            bob.send_text(BOB_TOKEN)
            assert alice.receive_json() == {"type": "workspace.resync"}
            assert bob.receive_json() == {"type": "workspace.resync"}
            upload(http, "orchid.txt", NOTE)
            for _ in range(20):
                message = alice.receive_json()
                if message == {"type": "documents.changed"}:
                    break
            else:
                pytest.fail("No document change hint")
            assert bob.receive_json() == {"type": "ping"}
            worker(settings)
            for _ in range(30):
                if alice.receive_json() == {"type": "notifications.changed"}:
                    break
            else:
                pytest.fail("No inbox change hint")
        with http.websocket_connect("/api/v1/events", headers=origin) as reconnected:
            reconnected.send_text(ALICE_TOKEN)
            assert reconnected.receive_json() == {"type": "workspace.resync"}
            assert http.get("/api/v1/notifications/unread-count", headers=ALICE).json() == {"count": 1}


def test_retention_removes_expired_history_and_notifications(client: TestClient, settings: Settings) -> None:
    from datetime import timedelta

    from app.schemas import Conversation, Notification, Turn, now

    old = now() - timedelta(days=91)
    with open_runtime(settings) as runtime:
        conversation_record = Conversation(id="old-chat", owner_id="alice", title="Expired", created_at=old)
        assert runtime.platform.create(conversation_record)
        assert runtime.platform.create(Turn(
            owner_id="alice", conversation_id="old-chat", request_id="old-turn", question="Old question",
            answer="Old answer", citations=[], abstained=True, created_at=old, document_ids=[],
        ))
        assert runtime.platform.create(Notification(
            id="old-alert", owner_id="alice", resource_id="old-file", title="Ready", body="A document is ready.",
            type="document_ready", created_at=old,
        ))
    retained = conversation(client)
    with open_runtime(settings) as runtime:
        retention = settings.model_copy(update={"conversation_retention_days": 90})
        assert run_once(runtime.platform, runtime.models, retention) == 0
    assert client.get("/api/v1/conversations/old-chat", headers=ALICE).status_code == 404
    assert client.get(f"/api/v1/conversations/{retained}", headers=ALICE).status_code == 200
    assert client.get("/api/v1/notifications", headers=ALICE).json() == []


def test_redis_quota_is_shared_and_recovers(settings: Settings) -> None:
    from os import environ
    from time import monotonic, sleep
    from uuid import uuid4

    from redis.exceptions import ConnectionError as RedisConnectionError

    endpoint = environ.get("DOCUMIND_TEST_REDIS_URL")
    if not endpoint:
        pytest.skip("Set DOCUMIND_TEST_REDIS_URL to test with a disposable Redis server.")
    config = settings.model_copy(update={
        "redis_url": SecretStr(endpoint), "redis_key_prefix": f"documind:test:{uuid4().hex}",
        "rate_window_seconds": 2, "chat_rate_limit": 1, "upload_rate_limit": 1,
    })
    with TestClient(create_app(config)) as first, TestClient(create_app(config)) as second:
        chat_id = conversation(first)
        payload = {"question": QUESTION, "request_id": "redis-first"}
        saved = events(submit(first, chat_id, payload))["answer.completed"]
        assert events(submit(second, chat_id, payload))["answer.completed"] == saved
        denied = events(submit(second, chat_id, {**payload, "request_id": "redis-next"}))
        assert denied["turn.failed"]["code"] == "rate_limited"
        assert denied["turn.failed"]["retry_after"] >= 1
        bob_chat = conversation(second, BOB)
        assert "answer.completed" in events(submit(second, bob_chat, payload, BOB))
        upload(first, "orchid.txt", NOTE)
        limited = second.post("/api/v1/documents/upload", files={"file": ("orchid.txt", NOTE)}, headers=ALICE)
        assert limited.status_code == 429
        assert int(limited.headers["Retry-After"]) >= 1
        with patch("redis.Redis.eval", side_effect=RedisConnectionError):
            unavailable = events(submit(second, chat_id, {**payload, "request_id": "redis-outage"}))
            assert unavailable["turn.failed"]["code"] == "quota_unavailable"
            assert events(submit(second, chat_id, payload))["answer.completed"] == saved
        expiry = monotonic() + 4
        while monotonic() < expiry:
            completed = events(submit(second, chat_id, {**payload, "request_id": "redis-next"}))
            if "answer.completed" in completed:
                break
            sleep(0.1)
        else:
            pytest.fail("The shared quota did not reset")


def test_model_provider_switch_reindexes_existing_document(client: TestClient, settings: Settings) -> None:
    class TestVertex(LocalModels):
        embedding_model = "test-vertex-revision"

        def close(self) -> None:
            pass

    document_id = upload(client, "orchid.txt", NOTE)
    worker(settings)
    new_settings = settings.model_copy(update={"model_provider": "vertex"})
    path = f"/api/v1/documents/{document_id}"
    with (
        patch("app.providers.vertex.VertexModels", return_value=TestVertex()) as provider,
        TestClient(create_app(new_settings)) as switched,
    ):
        assert switched.post(path + "/reindex", headers=BOB).status_code == 404
        assert switched.post(path + "/reindex", headers=ALICE).json()["status"] == "queued"
        assert switched.post(path + "/reindex", headers=ALICE).json()["status"] == "queued"
        worker(new_settings)
        assert switched.get(path, headers=ALICE).json()["status"] == "ready"
        chat_id = conversation(switched)
        result = events(submit(switched, chat_id, {"question": QUESTION}))
        assert "200 milliliters" in result["answer.completed"]["answer"]
    assert provider.call_count == 2
    with LocalPlatform(settings).connect() as db:
        assert db.execute("SELECT DISTINCT model FROM passages").fetchall() == [("test-vertex-revision",)]
