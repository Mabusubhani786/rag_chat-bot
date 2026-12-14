"""Document lifecycle rules shared by the API and worker."""

from hashlib import sha256
from time import time

from app.core.config import Settings
from app.core.errors import AppError, missing
from app.modules.parsing import filename_for
from app.providers.contracts import Platform
from app.schemas import Actor, Document, DocumentStatus, Job, now


def get_document(platform: Platform, owner: Actor, document_id: str) -> Document:
    """Load a visible document strictly within the authenticated owner's scope."""
    document = platform.get(Document, owner, document_id)
    if document is None or document.status == "deleted":
        raise missing()
    return document


def apply_revision(platform: Platform, document: Document) -> bool:
    """Persist the new document state and its durable audit/job event together."""
    event = Job(
        id=sha256(f"{document.id}:{document.revision}".encode()).hexdigest()[:32],
        document_id=document.id,
        owner_id=document.owner_id,
        revision=document.revision,
        attempt_id=document.attempt_id,
        status=document.status,
        error=document.error,
        created_at=document.updated_at,
    )
    return platform.transition(document, event)


def register(
    platform: Platform, settings: Settings, actor: Actor, file_id: str, *, conversation_id: str | None = None
) -> Document:
    """Schedule authorized storage files without duplicating work on replay."""
    existing = platform.get(Document, actor, file_id)
    if existing:
        if existing.status == "deleted":
            raise missing()
        return existing
    info = platform.file_info(actor, file_id)
    if not 0 < info.size <= settings.max_upload_bytes:
        raise AppError(413, "file_size", "The file is empty or exceeds the upload limit.")
    try:
        name = filename_for(info.name)
    except ValueError as error:
        raise AppError(415, "unsupported_format", str(error)) from error
    document = Document(
        id=file_id, filename=name, size=info.size, owner_id=actor.id, due=int(time()), conversation_id=conversation_id
    )
    if apply_revision(platform, document):
        return document
    return get_document(platform, actor, file_id)


def revise(document: Document, state: DocumentStatus, **changes: object) -> Document:
    """Derive the next immutable revision."""
    return document.model_copy(
        update={
            "status": state,
            "revision": document.revision + 1,
            "updated_at": now(),
            **changes,
        }
    )


def retry(platform: Platform, actor: Actor, document_id: str) -> Document:
    """Queue a new processing attempt for a failed document."""
    current = get_document(platform, actor, document_id)
    if current.status == "queued":
        return current
    if current.status != "failed":
        raise AppError(409, "document_state", "Only failed documents can be retried.")
    updated = revise(current, "queued", error=None, due=int(time()), attempts=0)
    if not apply_revision(platform, updated):
        raise AppError(409, "document_state", "The document state changed. Refresh and try again.")
    return updated


def reindex(platform: Platform, actor: Actor, document_id: str, embedding_model: str) -> Document:
    """Queue an owned document indexed by a previous model for reprocessing."""
    current = get_document(platform, actor, document_id)
    if current.status in ("queued", "processing") or (
        current.status == "ready" and current.embedding_model == embedding_model
    ):
        return current
    if current.status != "ready":
        raise AppError(409, "document_state", "Reindexing requires a ready document. Retry failed documents first.")
    updated = revise(current, "queued", error=None, due=int(time()), attempts=0, chunk_count=0)
    if not apply_revision(platform, updated):
        raise AppError(409, "document_state", "The document state changed. Refresh and try again.")
    return updated


def delete(platform: Platform, actor: Actor, document_id: str) -> None:
    """Block retrieval immediately and queue physical cleanup."""
    current = platform.get(Document, actor, document_id)
    if current is None:
        raise missing()
    if current.status in ("deleting", "deleted"):
        return
    due = max(int(time()), current.due) if current.status == "processing" else int(time())
    updated = revise(current, "deleting", due=due, error=None)
    if not apply_revision(platform, updated):
        raise AppError(409, "document_state", "The document state changed. Refresh and try again.")
