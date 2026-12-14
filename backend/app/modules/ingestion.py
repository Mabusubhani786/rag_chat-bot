"""Durable, lease-based ingestion and deletion worker operations."""

import logging
import subprocess
import sys
from datetime import timedelta
from hashlib import sha256
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import TypeAdapter

from app.core.config import Settings
from app.core.errors import AppError, unavailable
from app.modules.documents import apply_revision, revise
from app.providers.contracts import Models, Platform, Workspace
from app.schemas import Actor, Document, Passage, new_id, now

LOGGER = logging.getLogger(__name__)
PAGES = TypeAdapter(list[tuple[int | None, str]])
SPLITTER = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=120)
MAX_AUTOMATIC_ATTEMPTS = 3


def parse_document(settings: Settings, name: str, data: bytes) -> list[tuple[int | None, str]]:
    """Scan originals before passing them to an isolated parser subprocess."""
    with TemporaryDirectory(prefix="rag-parser-") as directory:
        path = Path(directory) / "original"
        if settings.clamdscan:
            path.write_bytes(data)
            try:
                result = subprocess.run(
                    [settings.clamdscan, "--fdpass", str(path)],
                    cwd=directory,
                    capture_output=True,
                    timeout=settings.parser_timeout,
                    check=False,
                    env={},
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                raise AppError(503, "scanner_unavailable", "File scanning is unavailable. Processing will retry.") from error
            if result.returncode == 1:
                raise AppError(422, "unsafe_file", "The file did not pass malware scanning.")
            if result.returncode != 0:
                raise AppError(503, "scanner_unavailable", "File scanning is unavailable. Processing will retry.")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "app.modules.parsing", Path(name).suffix.lower(), str(settings.max_pages)],
                input=data,
                cwd=directory,
                env={},
                capture_output=True,
                timeout=settings.parser_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise AppError(422, "parser_timeout", "The document took too long to parse.") from error
    if result.returncode:
        raise AppError(
            422, "invalid_document", "The document could not be parsed within the supported format and limits."
        )
    return PAGES.validate_json(result.stdout)


def prepare_passages(
    document: Document, attempt_id: str, embedding_model: str, pages: list[tuple[int | None, str]], limit: int
) -> list[Passage]:
    """Split text while preserving original page numbers and deterministic chunk IDs."""
    passages: list[Passage] = []
    for page, text in pages:
        for chunk in SPLITTER.split_text(text):
            ordinal = len(passages)
            if ordinal >= limit:
                raise AppError(422, "chunk_limit", "The document contains too many text passages.")
            passages.append(
                Passage(
                    id=sha256(f"{attempt_id}:{ordinal}".encode()).hexdigest()[:32],
                    owner_id=document.owner_id,
                    document_id=document.id,
                    attempt_id=attempt_id,
                    embedding_model=embedding_model,
                    page=page,
                    chunk_index=ordinal,
                    text=chunk,
                )
            )
    if not passages:
        raise AppError(422, "no_text", "No searchable text was found in the document.")
    return passages


def run_once(
    platform: Platform, models: Models, settings: Settings, *, maintenance_due: bool = True
) -> int:
    """Claim eligible work and advance it through a durable state transition."""
    processed = 0
    for document in platform.pending(int(time())):
        try:
            if document.status == "deleting":
                _clean(platform, settings, document)
            else:
                _ingest(platform, models, settings, document)
            processed += 1
        except Exception as error:
            LOGGER.warning("worker_operation_failed document=%s type=%s", document.id, type(error).__name__)
    if (processed or maintenance_due) and isinstance(platform, Workspace):
        current = now()
        cutoff = current - timedelta(days=settings.conversation_retention_days) if settings.conversation_retention_days else None
        platform.maintain(cutoff, current - timedelta(days=settings.notification_retention_days))
    return processed


def _clean(platform: Platform, settings: Settings, document: Document) -> None:
    claimed = revise(document, "deleting", due=int(time()) + settings.worker_lease_seconds)
    if not apply_revision(platform, claimed):
        return
    owner = Actor(id=document.owner_id, token="")
    try:
        platform.remove_passages(owner, document.id)
        platform.remove_file(owner, document.id)
    except Exception:
        apply_revision(platform, revise(claimed, "deleting", due=int(time()) + 30, error="Cleanup will retry."))
        raise
    apply_revision(platform, revise(claimed, "deleted", due=0, chunk_count=0, error=None))


def _ingest(platform: Platform, models: Models, settings: Settings, document: Document) -> None:
    owner = Actor(id=document.owner_id, token="")
    attempt_id = new_id()
    claimed = revise(
        document,
        "processing",
        due=int(time()) + settings.worker_lease_seconds,
        attempt_id=attempt_id,
        attempts=document.attempts + 1,
        error=None,
    )
    if not apply_revision(platform, claimed):
        return
    previous_removed = document.attempt_id is None
    try:
        if document.attempt_id:
            platform.remove_passages(owner, document.id, document.attempt_id)
            previous_removed = True
        if claimed.attempts > MAX_AUTOMATIC_ATTEMPTS:
            raise AppError(422, "worker_attempts", "Processing could not complete. Retry the document to start again.")
        raw = platform.read_file(owner, document.id)
        if not 0 < len(raw) <= settings.max_upload_bytes:
            raise AppError(422, "file_size", "The file is empty or exceeds the upload limit.")
        pages = parse_document(settings, document.filename, raw)
        passages = prepare_passages(document, attempt_id, models.embedding_model, pages, settings.max_chunks)
        for start in range(0, len(passages), 24):
            batch = passages[start : start + 24]
            vectors = models.embed([p.text for p in batch])
            if len(vectors) != len(batch) or any(len(vector) != 384 or not all(map(isfinite, vector)) for vector in vectors):
                raise unavailable()
            current = platform.get(Document, owner, document.id)
            if current is None or current.revision != claimed.revision or int(time()) >= claimed.due:
                platform.remove_passages(owner, document.id, attempt_id)
                return
            platform.index(batch, vectors)
        try:
            platform.verify_index(passages)
        except Exception as error:
            raise AppError(503, "index_unavailable", "The search index could not be verified. Retry the document.") from error
    except Exception as error:
        try:
            platform.remove_passages(owner, document.id, attempt_id)
        except Exception:
            LOGGER.warning("ingestion_cleanup_pending document=%s", document.id)
        transient = not isinstance(error, AppError) or error.status >= 500
        should_retry = transient and claimed.attempts < MAX_AUTOMATIC_ATTEMPTS
        message = error.message if isinstance(error, AppError) else "Document processing failed. Retry the document."
        if isinstance(error, AppError) and error.code == "scanner_unavailable" and not should_retry:
            message = "File scanning could not complete. Retry the document once the scanner is available."
        if should_retry:
            apply_revision(platform, revise(
                claimed, "queued", error=message, due=int(time()) + 15 * claimed.attempts,
                attempt_id=claimed.attempt_id if previous_removed else document.attempt_id,
            ))
        else:
            apply_revision(platform, revise(
                claimed, "failed", error=message, due=0,
                attempt_id=claimed.attempt_id if previous_removed else document.attempt_id,
            ))
        return

    ready = revise(claimed, "ready", due=0, chunk_count=len(passages), embedding_model=models.embedding_model)
    if not apply_revision(platform, ready):
        platform.remove_passages(owner, document.id, attempt_id)
