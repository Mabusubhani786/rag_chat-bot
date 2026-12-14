"""Translate document lifecycle events into safe, deduplicated inbox entries."""

from hashlib import sha256

from app.schemas import Job, Notification

DETAILS = {
    "ready": ("Document ready", "A document is ready to use in chat."),
    "failed": ("Document processing failed", "Open the document to review its status and retry."),
    "deleted": ("Document deleted", "A document and its searchable passages were removed."),
}


def document_notification(job: Job) -> Notification | None:
    """Use the durable job ID as the idempotency key for one lifecycle event."""
    title, body = DETAILS.get(job.status, ("", ""))
    kind = {
        "ready": "document_ready",
        "failed": "document_processing_failed",
        "deleted": "document_deleted",
    }.get(job.status)
    if job.status == "deleting" and job.error:
        # Cleanup uses a distinct stable ID for one notification per document.
        return Notification(
            id=sha256(f"{job.document_id}:cleanup-failure".encode()).hexdigest()[:32],
            owner_id=job.owner_id,
            type="document_deletion_failed",
            resource_id=job.document_id,
            title="Document cleanup delayed",
            body="The document is unavailable while cleanup retries.",
            created_at=job.created_at,
        )
    if kind is None:
        return None
    return Notification(
        id=job.id,
        owner_id=job.owner_id,
        type=kind,
        resource_id=job.document_id,
        title=title,
        body=body,
        created_at=job.created_at,
    )
