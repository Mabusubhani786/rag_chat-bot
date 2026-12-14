"""API contracts and persisted domain records."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ResourceId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,35}$")]
DocumentStatus = Literal["queued", "processing", "ready", "failed", "deleting", "deleted"]
CHAT_ATTACHMENT_LIMIT = 20


def new_id() -> str:
    """Create a stable Appwrite-compatible identifier."""
    return uuid4().hex


def now() -> datetime:
    """Return the current timezone-aware UTC time."""
    return datetime.now(UTC)


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterDocument(InputModel):
    file_id: ResourceId


class CreateConversation(InputModel):
    title: str = Field(min_length=1, max_length=160)


class AskQuestion(InputModel):
    question: str = Field(min_length=1, max_length=4000)
    document_ids: list[ResourceId] = Field(default_factory=list, max_length=CHAT_ATTACHMENT_LIMIT)
    request_id: ResourceId = Field(default_factory=new_id)


class ClerkAccess(BaseModel):
    session_key: str
    authorized_party: str
    token_issued_at: datetime
    token_expires_at: datetime


class Actor(BaseModel):
    id: ResourceId
    token: str = Field(exclude=True, repr=False)
    clerk_access: ClerkAccess | None = Field(default=None, exclude=True, repr=False)


class UserProfile(BaseModel):
    """App-owned profile keyed by the verified Clerk user ID."""

    id: ResourceId
    owner_id: ResourceId
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class DocumentView(BaseModel):
    id: ResourceId
    filename: str
    size: int
    status: DocumentStatus = "queued"
    chunk_count: int = 0
    error: str | None = None
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class Document(DocumentView):
    owner_id: ResourceId
    conversation_id: ResourceId | None = None
    revision: int = 0
    attempt_id: ResourceId | None = None
    embedding_model: str | None = None
    due: int = 0
    attempts: int = 0


class ConversationView(BaseModel):
    id: ResourceId = Field(default_factory=new_id)
    title: str
    created_at: datetime = Field(default_factory=now)


class Conversation(ConversationView):
    owner_id: ResourceId
    attachment_ids: list[ResourceId] = Field(default_factory=list)


class Passage(BaseModel):
    id: ResourceId
    owner_id: ResourceId
    document_id: ResourceId
    attempt_id: ResourceId
    embedding_model: str
    page: int | None = None
    chunk_index: int
    text: str
    score: float = 0


class Citation(BaseModel):
    document_id: ResourceId
    chunk_id: ResourceId
    filename: str
    page: int | None
    quote: str


class TurnView(BaseModel):
    id: ResourceId = Field(default_factory=new_id)
    request_id: ResourceId
    conversation_id: ResourceId
    question: str
    answer: str
    citations: list[Citation]
    abstained: bool
    source_document_ids: list[ResourceId] = Field(default_factory=list)
    started_at: datetime | None = None
    created_at: datetime = Field(default_factory=now)


class Turn(TurnView):
    owner_id: ResourceId
    document_ids: list[ResourceId]


class JobView(BaseModel):
    id: ResourceId
    document_id: ResourceId
    revision: int
    attempt_id: ResourceId | None
    status: DocumentStatus
    error: str | None
    created_at: datetime


class Job(JobView):
    owner_id: ResourceId


class NotificationView(BaseModel):
    id: ResourceId
    type: Literal["document_ready", "document_processing_failed", "document_deleted", "document_deletion_failed"]
    resource_id: ResourceId
    title: str
    body: str
    created_at: datetime
    read_at: datetime | None = None


class Notification(NotificationView):
    owner_id: ResourceId


class UnreadCount(BaseModel):
    count: int


class IdentityView(BaseModel):
    id: ResourceId


class HealthView(BaseModel):
    status: Literal["ok", "ready"]
