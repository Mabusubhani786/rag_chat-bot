"""Versioned FastAPI endpoints for document ingestion and grounded chat."""

import logging
from collections.abc import Iterator
from typing import Annotated, cast
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.core.errors import AppError, missing
from app.core.runtime import Runtime
from app.modules.chat import turn_id, visible_turn
from app.modules.documents import delete, get_document, register, reindex, retry
from app.modules.parsing import filename_for
from app.providers.contracts import Workspace
from app.schemas import (
    Actor,
    AskQuestion,
    Citation,
    Conversation,
    ConversationView,
    CreateConversation,
    Document,
    DocumentView,
    HealthView,
    IdentityView,
    Job,
    JobView,
    NotificationView,
    RegisterDocument,
    ResourceId,
    Turn,
    TurnView,
    UnreadCount,
    UserProfile,
    new_id,
)


def get_runtime(request: Request) -> Runtime:
    """Access providers created by the application lifespan."""
    return cast(Runtime, request.app.state.runtime)


RuntimeDep = Annotated[Runtime, Depends(get_runtime)]
bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=100_000)]
LOGGER = logging.getLogger(__name__)


def get_actor(runtime: RuntimeDep, credentials: Credentials) -> Actor:
    """Validate the bearer token and derive the owner from its verified identity."""
    return authenticate(runtime, credentials.credentials if credentials else "")


def authenticate(runtime: Runtime, token: str) -> Actor:
    """Validate the shared bearer credential format for HTTP and WebSockets."""
    if not token or not token.isascii() or len(token) > 4096 or any(ord(char) < 33 for char in token):
        raise AppError(401, "unauthorized", "A valid bearer token is required.")
    return runtime.authenticate(token)


def workspace_for(runtime: Runtime) -> Workspace:
    """Expose workspace features on the supported storage adapters."""
    if not isinstance(runtime.platform, Workspace):
        raise missing()
    return runtime.platform


ActorDep = Annotated[Actor, Depends(get_actor)]


def owned_conversation(runtime: RuntimeDep, actor: ActorDep, conversation_id: ResourceId) -> Conversation:
    """Resolve a conversation before sending response headers."""
    conversation = runtime.platform.get(Conversation, actor, conversation_id)
    if conversation is None:
        raise missing()
    return conversation


ConversationDep = Annotated[Conversation, Depends(owned_conversation)]
router = APIRouter(prefix="/api/v1")


@router.get("/health/live", tags=["health"])
def live() -> HealthView:
    return HealthView(status="ok")


@router.get("/health/ready", tags=["health"])
def ready(runtime: RuntimeDep) -> HealthView:
    runtime.platform.ready()
    return HealthView(status="ready")


@router.get("/me", tags=["identity"])
def identity(actor: ActorDep, runtime: RuntimeDep) -> IdentityView:
    if runtime.sync_profile is not None:
        runtime.sync_profile(actor)
    elif runtime.settings.clerk_issuer and runtime.platform.get(UserProfile, actor, actor.id) is None:
        runtime.platform.create(UserProfile(id=actor.id, owner_id=actor.id))
    return IdentityView(id=actor.id)


@router.post("/documents", tags=["documents"], status_code=202)
def register_document(body: RegisterDocument, runtime: RuntimeDep, actor: ActorDep) -> DocumentView:
    if runtime.limits is not None and runtime.platform.get(Document, actor, body.file_id) is None:
        runtime.limits.consume(actor.id, "upload")
    return register(runtime.platform, runtime.settings, actor, body.file_id)


def local_upload_router(max_upload_bytes: int) -> APIRouter:
    """Provide a multipart stand-in for direct Storage uploads in the local environment."""
    upload_router = APIRouter(prefix="/api/v1", tags=["documents"])

    def store_upload(
        runtime: Runtime, actor: Actor, file: UploadFile, conversation_id: str | None = None
    ) -> DocumentView:
        try:
            name = filename_for(file.filename or "")
        except ValueError as error:
            raise AppError(415, "unsupported_format", str(error)) from error
        data = file.file.read(runtime.settings.max_upload_bytes + 1)
        if not 0 < len(data) <= runtime.settings.max_upload_bytes:
            raise AppError(413, "file_size", "The file is empty or exceeds the upload limit.")
        if runtime.limits is not None:
            runtime.limits.consume(actor.id, "upload")
        file_id = new_id()
        runtime.platform.put_file(actor, file_id, name, data)
        try:
            return register(runtime.platform, runtime.settings, actor, file_id, conversation_id=conversation_id)
        except AppError as error:
            if error.status < 500:
                runtime.platform.remove_file(actor, file_id)
            raise

    @upload_router.post(
        "/documents/upload",
        status_code=202,
        max_body_size=max_upload_bytes + 65_536,
        form_limits={"max_fields": 0, "max_files": 1},
    )
    def upload(runtime: RuntimeDep, actor: ActorDep, file: Annotated[UploadFile, File()]) -> DocumentView:
        return store_upload(runtime, actor, file)

    @upload_router.post(
        "/conversations/{conversation_id}/documents/upload",
        status_code=202,
        max_body_size=max_upload_bytes + 65_536,
        form_limits={"max_fields": 0, "max_files": 1},
    )
    def upload_chat_attachment(
        runtime: RuntimeDep, actor: ActorDep, conversation: ConversationDep, file: Annotated[UploadFile, File()]
    ) -> DocumentView:
        """Upload an original and register it as a source for this conversation."""
        return store_upload(runtime, actor, file, conversation.id)

    return upload_router


@router.get("/documents", tags=["documents"])
def documents(runtime: RuntimeDep, actor: ActorDep, limit: Limit = 25, offset: Offset = 0) -> list[DocumentView]:
    return list(runtime.platform.list_records(Document, actor, limit=limit, offset=offset))


@router.get("/documents/{document_id}", tags=["documents"])
def document(runtime: RuntimeDep, actor: ActorDep, document_id: ResourceId) -> DocumentView:
    return get_document(runtime.platform, actor, document_id)


@router.get("/documents/{document_id}/jobs", tags=["documents"])
def document_jobs(
    runtime: RuntimeDep,
    actor: ActorDep,
    document_id: ResourceId,
    limit: Limit = 25,
    offset: Offset = 0,
) -> list[JobView]:
    get_document(runtime.platform, actor, document_id)
    return list(runtime.platform.list_records(Job, actor, scope=document_id, limit=limit, offset=offset))


@router.get("/documents/{document_id}/content", tags=["documents"])
def document_content(runtime: RuntimeDep, actor: ActorDep, document_id: ResourceId) -> Response:
    source = get_document(runtime.platform, actor, document_id)
    if source.status != "ready":
        raise missing()
    content = runtime.platform.read_file(actor, document_id)
    current = get_document(runtime.platform, actor, document_id)
    if current.status != "ready" or current.revision != source.revision:
        raise missing()
    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(source.filename, safe='')}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/documents/{document_id}/retry", tags=["documents"], status_code=202)
def retry_document(runtime: RuntimeDep, actor: ActorDep, document_id: ResourceId) -> DocumentView:
    if runtime.limits is not None and get_document(runtime.platform, actor, document_id).status == "failed":
        runtime.limits.consume(actor.id, "retry")
    return retry(runtime.platform, actor, document_id)


@router.delete("/documents/{document_id}", tags=["documents"], status_code=202)
def delete_document(runtime: RuntimeDep, actor: ActorDep, document_id: ResourceId) -> Response:
    delete(runtime.platform, actor, document_id)
    return Response(status_code=202)


@router.post("/documents/{document_id}/reindex", tags=["documents"], status_code=202)
def reindex_document(runtime: RuntimeDep, actor: ActorDep, document_id: ResourceId) -> DocumentView:
    current = get_document(runtime.platform, actor, document_id)
    if runtime.limits is not None and current.status == "ready" and current.embedding_model != runtime.models.embedding_model:
        runtime.limits.consume(actor.id, "retry")
    return reindex(runtime.platform, actor, document_id, runtime.models.embedding_model)


@router.post("/conversations", tags=["conversations"], status_code=201)
def new_conversation(body: CreateConversation, runtime: RuntimeDep, actor: ActorDep) -> ConversationView:
    conversation = Conversation(owner_id=actor.id, title=body.title)
    if not runtime.platform.create(conversation):
        raise AppError(409, "conversation_conflict", "The conversation could not be created. Try again.")
    return conversation


@router.get("/conversations", tags=["conversations"])
def conversations(
    runtime: RuntimeDep,
    actor: ActorDep,
    limit: Limit = 25,
    offset: Offset = 0,
) -> list[ConversationView]:
    return list(runtime.platform.list_records(Conversation, actor, limit=limit, offset=offset))


@router.get("/conversations/{conversation_id}", tags=["conversations"])
def conversation_details(conversation: ConversationDep) -> ConversationView:
    return conversation


@router.get("/conversations/{conversation_id}/documents", tags=["conversations"])
def conversation_documents(runtime: RuntimeDep, actor: ActorDep, conversation: ConversationDep) -> list[DocumentView]:
    """Return the chat's attachment history, including removed sources."""
    return [
        document
        for identifier in conversation.attachment_ids
        if (document := runtime.platform.get(Document, actor, identifier)) is not None
        and document.conversation_id == conversation.id
    ]


@router.get("/conversations/{conversation_id}/documents/{document_id}/jobs", tags=["conversations"])
def conversation_document_jobs(
    runtime: RuntimeDep, actor: ActorDep, conversation: ConversationDep, document_id: ResourceId,
    limit: Limit = 25, offset: Offset = 0,
) -> list[JobView]:
    """Read only the ingestion audit records belonging to an attached file."""
    if document_id not in conversation.attachment_ids:
        raise missing()
    return list(runtime.platform.list_records(Job, actor, scope=document_id, limit=limit, offset=offset))


@router.delete("/conversations/{conversation_id}", tags=["conversations"], status_code=202)
def delete_conversation(runtime: RuntimeDep, actor: ActorDep, conversation_id: ResourceId) -> Response:
    workspace_for(runtime).delete_conversation(actor, conversation_id)
    return Response(status_code=202)


@router.get("/notifications", tags=["notifications"])
def notifications(runtime: RuntimeDep, actor: ActorDep, limit: Limit = 25, offset: Offset = 0) -> list[NotificationView]:
    return list(workspace_for(runtime).notifications(actor, limit, offset))


@router.get("/notifications/unread-count", tags=["notifications"])
def unread_notifications(runtime: RuntimeDep, actor: ActorDep) -> UnreadCount:
    return UnreadCount(count=workspace_for(runtime).unread_count(actor))


@router.post("/notifications/{identifier}/read", tags=["notifications"])
def read_notification(runtime: RuntimeDep, actor: ActorDep, identifier: ResourceId) -> NotificationView:
    return workspace_for(runtime).mark_read(actor, identifier)


@router.post("/notifications/read-all", tags=["notifications"], status_code=204)
def read_all_notifications(runtime: RuntimeDep, actor: ActorDep) -> Response:
    workspace_for(runtime).mark_all_read(actor)
    return Response(status_code=204)


@router.get("/conversations/{conversation_id}/messages", tags=["conversations"])
def messages(
    runtime: RuntimeDep,
    actor: ActorDep,
    conversation: ConversationDep,
    limit: Limit = 25,
    offset: Offset = 0,
) -> list[TurnView]:
    turns = runtime.platform.list_records(Turn, actor, scope=conversation.id, limit=limit, offset=offset)
    return [visible_turn(runtime.platform, actor, turn) for turn in turns]


@router.post("/conversations/{conversation_id}/turns", tags=["chat"], response_class=EventSourceResponse)
def chat(
    request: Request,
    response: Response,
    body: AskQuestion,
    runtime: RuntimeDep,
    actor: ActorDep,
    conversation: ConversationDep,
    credentials: Credentials,
) -> Iterator[ServerSentEvent]:
    response.headers["Cache-Control"] = "no-cache, no-transform"
    response.headers["X-Accel-Buffering"] = "no"
    identifier = turn_id(actor, conversation, body)
    yield ServerSentEvent(event="turn.accepted", id=f"{identifier}:1", data={"turn_id": identifier})
    yield ServerSentEvent(event="turn.status", id=f"{identifier}:2", data={"status": "retrieving"})

    def revalidate() -> None:
        if credentials is None or runtime.authenticate(credentials.credentials).id != actor.id:
            raise AppError(401, "unauthorized", "The session is no longer valid.")

    try:
        turn = runtime.chat.answer(actor, conversation, body, revalidate)
    except AppError as error:
        yield ServerSentEvent(
            event="turn.failed",
            id=f"{identifier}:3",
            data={
                "code": error.code,
                "message": error.message,
                "request_id": request.state.request_id,
                **({"retry_after": error.retry_after} if error.retry_after is not None else {}),
            },
        )
        return
    except Exception as error:
        LOGGER.error("chat_failed request_id=%s type=%s", request.state.request_id, type(error).__name__)
        yield ServerSentEvent(
            event="turn.failed",
            id=f"{identifier}:3",
            data={
                "code": "unavailable",
                "message": "Chat is temporarily unavailable.",
                "request_id": request.state.request_id,
            },
        )
        return
    yield ServerSentEvent(
        event="answer.completed",
        id=f"{identifier}:3",
        data=turn.model_dump(mode="json", include=set(TurnView.model_fields)),
    )


def get_turn(runtime: Runtime, actor: Actor, identifier: str) -> Turn:
    """Return only an authorized, currently visible persisted turn."""
    turn = runtime.platform.get(Turn, actor, identifier)
    if turn is None:
        raise missing()
    return visible_turn(runtime.platform, actor, turn)


@router.get("/turns/{identifier}", tags=["chat"])
def turn_details(runtime: RuntimeDep, actor: ActorDep, identifier: ResourceId) -> TurnView:
    return get_turn(runtime, actor, identifier)


@router.get("/turns/{identifier}/citations/{chunk_id}", tags=["chat"])
def citation_details(runtime: RuntimeDep, actor: ActorDep, identifier: ResourceId, chunk_id: ResourceId) -> Citation:
    turn = get_turn(runtime, actor, identifier)
    for citation in turn.citations:
        if citation.chunk_id == chunk_id:
            return citation
    raise missing()
