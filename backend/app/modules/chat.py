"""Authorize evidence, validate quotations, and persist recoverable chat turns."""

import hashlib
from collections.abc import Callable
from threading import Lock

from app.core.config import Settings
from app.core.errors import AppError, missing
from app.providers.contracts import Models, Platform, QuoteSelection
from app.providers.rate_limits import RateLimits
from app.schemas import Actor, AskQuestion, Citation, Conversation, Document, Passage, Turn, now

NO_EVIDENCE = "I couldn't find enough evidence in your documents to answer that question."


def turn_id(owner: Actor, conversation: Conversation, request: AskQuestion) -> str:
    """Scope each idempotency key to one owner and conversation."""
    return hashlib.sha256(f"{owner.id}:{conversation.id}:{request.request_id}".encode()).hexdigest()[:32]


def visible_turn(platform: Platform, owner: Actor, turn: Turn) -> Turn:
    """Hide previously cited content if its source is no longer available."""
    if platform.get(Conversation, owner, turn.conversation_id) is None:
        raise missing()
    source_ids = {citation.document_id for citation in turn.citations}
    if all(_ready(platform.get(Document, owner, doc_id)) for doc_id in source_ids):
        return turn
    return turn.model_copy(
        update={
            "answer": "This answer referenced a document that is no longer available.",
            "citations": [],
            "abstained": True,
        }
    )


def _ready(document: Document | None) -> bool:
    return document is not None and document.status == "ready"


class Chat:
    """Bound concurrency and execute the retrieval, selection, and persistence workflow."""

    def __init__(self, platform: Platform, models: Models, settings: Settings, limits: RateLimits | None = None) -> None:
        self.platform = platform
        self.models = models
        self.settings = settings
        self.limits = limits
        self.lock = Lock()
        self.active: set[str] = set()

    def answer(
        self, actor: Actor, conversation: Conversation, request: AskQuestion, check_identity: Callable[[], None]
    ) -> Turn:
        """Return a persisted answer, replaying successful idempotent requests."""
        identifier = turn_id(actor, conversation, request)
        scope = sorted(set(request.document_ids))
        existing = self.platform.get(Turn, actor, identifier)
        if existing:
            check_identity()
            return self._replay(actor, existing, request.question, scope)

        with self.lock:
            if actor.id in self.active or len(self.active) >= self.settings.max_concurrent_chats:
                raise AppError(429, "chat_busy", "Chat is busy. Try again shortly.")
            self.active.add(actor.id)
        try:
            if self.limits is not None:
                self.limits.consume(actor.id, "chat")
            return self._generate(actor, conversation, request, identifier, scope, check_identity)
        finally:
            with self.lock:
                self.active.discard(actor.id)

    def _replay(self, actor: Actor, existing: Turn, question: str, scope: list[str]) -> Turn:
        if existing.question != question or existing.document_ids != scope:
            raise AppError(409, "idempotency_conflict", "This request ID already belongs to a different question.")
        return visible_turn(self.platform, actor, existing)

    def _generate(
        self,
        actor: Actor,
        conversation: Conversation,
        request: AskQuestion,
        identifier: str,
        scope: list[str],
        check_identity: Callable[[], None],
    ) -> Turn:
        started_at = now()
        latest = self.platform.list_records(Turn, actor, scope=conversation.id, limit=4)
        history = [turn.question for turn in reversed(latest)]
        if conversation.attachment_ids and not set(scope).issubset(conversation.attachment_ids):
            raise missing()
        documents = self._documents(actor, scope or conversation.attachment_ids, conversation.id)
        if conversation.attachment_ids and not documents:
            raise AppError(409, "attachments_unavailable", "Wait for an attachment to finish processing or upload another file.")
        evidence = self._retrieve(actor, request.question, history, documents)
        selection = self.models.select(request.question, history, evidence) if evidence else QuoteSelection(quotes=[])
        citations = self._citations(actor, documents, evidence, selection)
        check_identity()
        answer = "\n\n".join(f"{citation.quote} [{index}]" for index, citation in enumerate(citations, 1))
        turn = Turn(
            id=identifier,
            owner_id=actor.id,
            request_id=request.request_id,
            conversation_id=conversation.id,
            document_ids=scope,
            source_document_ids=list(documents),
            started_at=started_at,
            question=request.question,
            answer=answer or NO_EVIDENCE,
            citations=citations,
            abstained=not citations,
        )
        if self.platform.create(turn):
            return visible_turn(self.platform, actor, turn)
        existing = self.platform.get(Turn, actor, identifier)
        if existing is None:
            if self.platform.get(Conversation, actor, conversation.id) is None:
                raise missing()
            raise AppError(409, "turn_conflict", "The turn changed. Retry with the same request ID.")
        return self._replay(actor, existing, request.question, scope)

    def _documents(self, actor: Actor, scope: list[str], conversation_id: str) -> dict[str, Document]:
        if scope:
            documents: list[Document] = []
            for document_id in scope:
                document = self.platform.get(Document, actor, document_id)
                if document is None or document.conversation_id not in (None, conversation_id):
                    raise missing()
                if document.status in ("deleting", "deleted"):
                    if document.conversation_id == conversation_id:
                        continue
                    raise missing()
                documents.append(document)
        else:
            documents = self.platform.list_records(Document, actor, status="ready", limit=40)
        return {
            document.id: document
            for document in documents
            if document.status == "ready"
            and document.conversation_id in (None, conversation_id)
            and document.attempt_id
            and document.embedding_model == self.models.embedding_model
        }

    def _retrieve(
        self,
        actor: Actor,
        question: str,
        history: list[str],
        documents: dict[str, Document],
    ) -> list[Passage]:
        attempts = [document.attempt_id for document in documents.values() if document.attempt_id]
        if not attempts:
            return []
        query_text = f"{history[-1]}\n{question}" if history and len(question.split()) <= 5 else question
        vector = self.models.embed([query_text], query=True)[0]
        matches = self.platform.retrieve(
            actor, vector, self.models.embedding_model, attempts, self.settings.max_evidence
        )
        return [
            match
            for match in matches
            if match.owner_id == actor.id
            and match.document_id in documents
            and match.attempt_id == documents[match.document_id].attempt_id
            and match.embedding_model == self.models.embedding_model
            and match.score >= self.settings.relevance_threshold
        ]

    def _citations(
        self,
        actor: Actor,
        documents: dict[str, Document],
        evidence: list[Passage],
        selection: QuoteSelection,
    ) -> list[Citation]:
        citations: list[Citation] = []
        seen_quotes: set[str] = set()
        for quote in selection.quotes:
            if quote.source > len(evidence):
                return []
            passage = evidence[quote.source - 1]
            text = quote.text.strip()
            if not text or text not in passage.text:
                return []
            if text in seen_quotes:
                continue
            current = self.platform.get(Document, actor, passage.document_id)
            if (
                current is None
                or current.status != "ready"
                or current.revision != documents[passage.document_id].revision
            ):
                return []
            citations.append(
                Citation(
                    document_id=current.id,
                    chunk_id=passage.id,
                    filename=current.filename,
                    page=passage.page,
                    quote=text,
                )
            )
            seen_quotes.add(text)
        return citations
