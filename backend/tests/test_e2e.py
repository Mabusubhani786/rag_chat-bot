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
