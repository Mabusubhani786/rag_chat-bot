"""Interfaces used by the API and ingestion worker."""

from collections.abc import Sequence
from datetime import datetime
from typing import Literal, Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel, Field

from app.core.errors import AppError, missing
from app.schemas import (
    CHAT_ATTACHMENT_LIMIT,
    Actor,
    Conversation,
    Document,
    Job,
    Notification,
    Passage,
    Turn,
    UserProfile,
)

Record = Document | Conversation | Job | Turn | UserProfile | Notification
RecordT = TypeVar("RecordT", Document, Conversation, Job, Turn, UserProfile, Notification)
Table = Literal["documents", "conversations", "messages", "ingestion_jobs", "profiles", "notifications"]


class FileInfo(BaseModel):
    """Metadata verified against an original file's permissions."""

    name: str
    size: int


class Quote(BaseModel):
    """A model-selected verbatim quote and its one-based evidence index."""

    source: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=1200)


class QuoteSelection(BaseModel):
    """Structured model output limited to evidence selection."""

    quotes: list[Quote] = Field(max_length=5)


class Originals(Protocol):
    """Owner-scoped storage for original document bytes."""

    def file_info(self, owner: Actor, file_id: str) -> FileInfo: ...
    def put_file(self, owner: Actor, file_id: str, name: str, data: bytes) -> None: ...
    def read_file(self, owner: Actor, file_id: str) -> bytes: ...
    def remove_file(self, owner: Actor, file_id: str) -> None: ...


class Platform(Originals, Protocol):
    """Identity, persistence, private file storage, and vector infrastructure."""

    def authenticate(self, token: str) -> Actor: ...
    def ready(self) -> None: ...
    def get(self, item_type: type[RecordT], owner: Actor, item_id: str) -> RecordT | None: ...
    def list_records(
        self,
        item_type: type[RecordT],
        owner: Actor,
        *,
        limit: int,
        offset: int = 0,
        scope: str | None = None,
        status: str | None = None,
    ) -> list[RecordT]: ...
    def create(self, item: Record) -> bool: ...
    def transition(self, document: Document, job: Job) -> bool: ...
    def pending(self, deadline: int) -> list[Document]: ...
    def index(self, passages: Sequence[Passage], vectors: Sequence[list[float]]) -> None: ...
    def verify_index(self, passages: Sequence[Passage]) -> None: ...
    def retrieve(
        self, owner: Actor, vector: list[float], model: str, attempt_ids: list[str], limit: int
    ) -> list[Passage]: ...
    def remove_passages(self, owner: Actor, document_id: str, attempt_id: str | None = None) -> None: ...


@runtime_checkable
class Workspace(Protocol):
    """Capabilities supported by the current local and Firestore workspaces."""

    def delete_conversation(self, owner: Actor, identifier: str) -> None: ...
    def notifications(self, owner: Actor, limit: int, offset: int = 0) -> list[Notification]: ...
    def unread_count(self, owner: Actor) -> int: ...
    def mark_read(self, owner: Actor, identifier: str) -> Notification: ...
    def mark_all_read(self, owner: Actor) -> None: ...
    def maintain(self, conversation_cutoff: datetime | None, notification_cutoff: datetime) -> None: ...


class Models(Protocol):
    """Embedding and evidence selection providers."""

    embedding_model: str

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]: ...
    def select(self, question: str, history: list[str], evidence: list[Passage]) -> QuoteSelection: ...


def table_for(item_type: type[Record]) -> Table:
    """Map domain records to their backing collections."""
    if item_type is UserProfile:
        return "profiles"
    if item_type is Document:
        return "documents"
    if item_type is Conversation:
        return "conversations"
    if item_type is Job:
        return "ingestion_jobs"
    if item_type is Notification:
        return "notifications"
    return "messages"


def add_attachment(conversation: Conversation | None, document: Document) -> Conversation:
    """Validate an attachment against the current conversation within the storage transaction."""
    if conversation is None or conversation.owner_id != document.owner_id:
        raise missing()
    if len(conversation.attachment_ids) >= CHAT_ATTACHMENT_LIMIT:
        raise AppError(409, "attachment_limit", f"A conversation can hold up to {CHAT_ATTACHMENT_LIMIT} files.")
    return conversation.model_copy(update={"attachment_ids": [*conversation.attachment_ids, document.id]})


def row_fields(item: Record) -> dict[str, str | int]:
    """Build indexed columns and store the typed record as JSON."""
    result: dict[str, str | int] = {"owner_id": item.owner_id, "payload": item.model_dump_json()}
    if isinstance(item, Document):
        result.update(status=item.status, due=item.due)
    if isinstance(item, Job):
        result["scope"] = item.document_id
    if isinstance(item, Turn):
        result["scope"] = item.conversation_id
    return result
