"""Store workspace records and embeddings in Firestore."""

from collections.abc import Callable, Sequence
from datetime import datetime
from itertools import batched
from math import isfinite
from time import time
from typing import cast

from firebase_admin import firestore
from google.api_core.exceptions import Conflict, GoogleAPIError
from google.cloud.firestore_v1 import Client, FieldFilter, Query, Transaction
from google.cloud.firestore_v1.aggregation import AggregationQuery
from google.cloud.firestore_v1.base_aggregation import AggregationResult
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure
from google.cloud.firestore_v1.vector import Vector
from google.cloud.firestore_v1.vector_query import VectorQuery

from app.core.errors import AppError, missing, unavailable
from app.modules.notifications import document_notification
from app.providers.contracts import Originals, Record, RecordT, add_attachment, table_for
from app.schemas import Actor, Conversation, Document, Job, Notification, Passage, Turn, now

VISIBLE_STATUSES = ("queued", "processing", "ready", "failed", "deleting")
PENDING_STATUSES = ("queued", "processing", "deleting")


class FirestorePlatform:
    """Store workspace data in Firestore alongside a configurable originals store."""

    def __init__(
        self, client: Client, originals: Originals, timeout: float, authenticate: Callable[[str], Actor]
    ) -> None:
        self.client = client
        self.timeout = timeout
        self.authenticate = authenticate
        self.file_info = originals.file_info
        self.put_file = originals.put_file
        self.read_file = originals.read_file
        self.remove_file = originals.remove_file

    def ready(self) -> None:
        try:
            self.client.collection("documents").limit(1).get(timeout=self.timeout)
        except GoogleAPIError as error:
            raise unavailable() from error

    def get(self, item_type: type[RecordT], owner: Actor, item_id: str) -> RecordT | None:
        snapshot = self.client.collection(table_for(item_type)).document(item_id).get(timeout=self.timeout)
        record = snapshot.to_dict()
        if record is None or record.get("owner_id") != owner.id:
            return None
        return item_type.model_validate({**record, "id": snapshot.id})

    def list_records(
        self,
        item_type: type[RecordT],
        owner: Actor,
        *,
        limit: int,
        offset: int = 0,
        scope: str | None = None,
        status: str | None = None,
    ) -> list[RecordT]:
        table = table_for(item_type)
        query = self.client.collection(table).where(filter=FieldFilter("owner_id", "==", owner.id))
        if scope is not None and table in ("ingestion_jobs", "messages"):
            field = "document_id" if table == "ingestion_jobs" else "conversation_id"
            query = query.where(filter=FieldFilter(field, "==", scope))
        if table == "documents":
            if status is not None and status not in VISIBLE_STATUSES:
                return []
            condition = FieldFilter("status", "==", status) if status else FieldFilter("status", "in", VISIBLE_STATUSES)
            query = query.where(filter=condition)
        snapshots = query.order_by("created_at", direction=Query.DESCENDING).offset(offset).limit(limit)
        return [
            item_type.model_validate({**(item.to_dict() or {}), "id": item.id})
            for item in snapshots.stream(timeout=self.timeout)
        ]

    def create(self, item: Record) -> bool:
        try:
            if isinstance(item, Turn):
                firestore.transactional(self._create_turn)(self.client.transaction(max_attempts=3), item)
                return True
            self.client.collection(table_for(type(item))).document(item.id).create(
                item.model_dump(exclude={"id"}), timeout=self.timeout
            )
        except Conflict:
            return False
        return True

    def _create_turn(self, transaction: Transaction, turn: Turn) -> None:
        parent = self.client.collection("conversations").document(turn.conversation_id)
        record = parent.get(transaction=transaction, timeout=self.timeout).to_dict()
        if record is None or record.get("owner_id") != turn.owner_id:
            raise missing()
        reference = self.client.collection("messages").document(turn.id)
        transaction.create(reference, turn.model_dump(exclude={"id"}))

    def delete_conversation(self, owner: Actor, identifier: str) -> None:
        firestore.transactional(self._delete_conversation)(self.client.transaction(max_attempts=3), owner, identifier)

    def _delete_conversation(self, transaction: Transaction, owner: Actor, identifier: str) -> None:
        reference = self.client.collection("conversations").document(identifier)
        record = reference.get(transaction=transaction, timeout=self.timeout).to_dict()
        if record is None or record.get("owner_id") != owner.id:
            raise missing()
        transaction.delete(reference)
        transaction.create(
            self.client.collection("conversation_deletions").document(identifier),
            {"owner_id": owner.id, "created_at": now()},
        )

    def notifications(self, owner: Actor, limit: int, offset: int = 0) -> list[Notification]:
        return self.list_records(Notification, owner, limit=limit, offset=offset)

    def _unread(self, owner: Actor) -> Query:
        return (
            self.client.collection("notifications")
            .where(filter=FieldFilter("owner_id", "==", owner.id))
            .where(filter=FieldFilter("read_at", "==", None))
        )

    def unread_count(self, owner: Actor) -> int:
        query = cast(AggregationQuery, self._unread(owner).count())
        result = cast(list[list[AggregationResult]], query.get(timeout=self.timeout))
        return int(result[0][0].value)

    def mark_read(self, owner: Actor, identifier: str) -> Notification:
        return cast(Notification, firestore.transactional(self._mark_read)(
            self.client.transaction(max_attempts=3), owner, identifier
        ))

    def _mark_read(self, transaction: Transaction, owner: Actor, identifier: str) -> Notification:
        reference = self.client.collection("notifications").document(identifier)
        record = reference.get(transaction=transaction, timeout=self.timeout).to_dict()
        if record is None or record.get("owner_id") != owner.id:
            raise missing()
        if record.get("read_at") is None:
            record["read_at"] = now()
            transaction.update(reference, {"read_at": record["read_at"]})
        return Notification.model_validate({**record, "id": identifier})

    def mark_all_read(self, owner: Actor) -> None:
        cutoff = now()
        update = firestore.transactional(self._mark_read_page)
        query = self._unread(owner).where(filter=FieldFilter("created_at", "<=", cutoff)).limit(100)
        while update(self.client.transaction(max_attempts=3), query, cutoff):
            pass

    def _mark_read_page(self, transaction: Transaction, query: Query, cutoff: datetime) -> bool:
        matches = query.get(transaction=transaction, timeout=self.timeout)
        for match in matches:
            transaction.update(match.reference, {"read_at": cutoff})
        return len(matches) == 100

    def maintain(self, conversation_cutoff: datetime | None, notification_cutoff: datetime) -> None:
        if conversation_cutoff is not None:
            expired = self.client.collection("conversations").where(
                filter=FieldFilter("created_at", "<=", conversation_cutoff)
            ).limit(20)
            for snapshot in expired.get(timeout=self.timeout):
                owner = Actor(id=(snapshot.to_dict() or {})["owner_id"], token="")
                try:
                    self.delete_conversation(owner, snapshot.id)
                except AppError as error:
                    if error.status != 404:
                        raise
        deletions = self.client.collection("conversation_deletions").order_by("created_at").limit(20)
        for snapshot in deletions.get(timeout=self.timeout):
            owner_id = (snapshot.to_dict() or {})["owner_id"]
            turns = (
                self.client.collection("messages")
                .where(filter=FieldFilter("owner_id", "==", owner_id))
                .where(filter=FieldFilter("conversation_id", "==", snapshot.id))
                .select([])
                .limit(100)
            ).get(timeout=self.timeout)
            batch = self.client.batch()
            for turn in turns:
                batch.delete(turn.reference)
            if len(turns) < 100:
                batch.delete(snapshot.reference)
            batch.commit(timeout=self.timeout)
        pending = self.client.collection("ingestion_jobs").where(
            filter=FieldFilter("notification_pending", "==", True)
        ).limit(50)
        deliver = firestore.transactional(self._deliver_notification)
        for snapshot in pending.get(timeout=self.timeout):
            deliver(self.client.transaction(max_attempts=3), snapshot.id, notification_cutoff)
        expired_notifications = self.client.collection("notifications").where(
            filter=FieldFilter("created_at", "<=", notification_cutoff)
        ).select([]).limit(100).get(timeout=self.timeout)
        if expired_notifications:
            batch = self.client.batch()
            for snapshot in expired_notifications:
                batch.delete(snapshot.reference)
            batch.commit(timeout=self.timeout)

    def _deliver_notification(self, transaction: Transaction, identifier: str, cutoff: datetime) -> None:
        event = self.client.collection("ingestion_jobs").document(identifier)
        data = event.get(transaction=transaction, timeout=self.timeout).to_dict()
        if not data or not data.get("notification_pending"):
            return
        notification = document_notification(Job.model_validate({**data, "id": identifier}))
        if notification is not None and notification.created_at > cutoff:
            reference = self.client.collection("notifications").document(notification.id)
            if not reference.get(transaction=transaction, timeout=self.timeout).exists:
                transaction.create(reference, notification.model_dump(exclude={"id"}))
        transaction.update(event, {"notification_pending": False})

    def transition(self, document: Document, job: Job) -> bool:
        commit = firestore.transactional(self._transition)
        return bool(commit(self.client.transaction(max_attempts=3), document, job))

    def _transition(self, transaction: Transaction, document: Document, job: Job) -> bool:
        reference = self.client.collection("documents").document(document.id)
        current = reference.get(transaction=transaction, timeout=self.timeout).to_dict()
        if document.revision == 0:
            if current is not None:
                return False
            if document.conversation_id is not None:
                parent_reference = self.client.collection("conversations").document(document.conversation_id)
                data = parent_reference.get(transaction=transaction, timeout=self.timeout).to_dict()
                parent = Conversation.model_validate({**data, "id": document.conversation_id}) if data else None
                updated = add_attachment(parent, document)
                transaction.update(parent_reference, {"attachment_ids": updated.attachment_ids})
            transaction.create(reference, document.model_dump(exclude={"id"}))
        else:
            if current is None or current.get("owner_id") != document.owner_id or (
                current.get("revision") != document.revision - 1
            ):
                return False
            if document.status == "ready" and (
                current.get("status") != "processing" or current.get("due", 0) <= int(time())
            ):
                return False
            transaction.set(reference, document.model_dump(exclude={"id"}))
        event = self.client.collection("ingestion_jobs").document(job.id)
        data = job.model_dump(exclude={"id"})
        if document_notification(job) is not None:
            data["notification_pending"] = True
        transaction.create(event, data)
        return True

    def pending(self, deadline: int) -> list[Document]:
        query = (
            self.client.collection("documents")
            .where(filter=FieldFilter("status", "in", PENDING_STATUSES))
            .where(filter=FieldFilter("due", "<=", deadline))
            .order_by("due")
            .limit(20)
        )
        return [Document.model_validate({**(item.to_dict() or {}), "id": item.id}) for item in query.stream(timeout=self.timeout)]

    def index(self, passages: Sequence[Passage], vectors: Sequence[list[float]]) -> None:
        if passages:
            firestore.transactional(self._index)(self.client.transaction(max_attempts=3), passages, vectors)

    def _index(self, transaction: Transaction, passages: Sequence[Passage], vectors: Sequence[list[float]]) -> None:
        passage = passages[0]
        reference = self.client.collection("documents").document(passage.document_id)
        record = reference.get(transaction=transaction, timeout=self.timeout).to_dict()
        if (
            record is None or record.get("owner_id") != passage.owner_id or record.get("status") != "processing"
            or record.get("attempt_id") != passage.attempt_id or record.get("due", 0) <= int(time())
        ):
            raise unavailable()
        collection = self.client.collection("chunks")
        for passage, embedding in zip(passages, vectors, strict=True):
            transaction.set(
                collection.document(passage.id),
                {**passage.model_dump(exclude={"id", "score"}), "embedding": Vector(embedding)},
            )

    def verify_index(self, passages: Sequence[Passage]) -> None:
        collection = self.client.collection("chunks")
        expected = {passage.id: passage for passage in passages}
        found = self.client.get_all(
            [collection.document(identifier) for identifier in expected],
            field_paths=["owner_id", "document_id", "attempt_id", "embedding_model", "embedding"],
            timeout=self.timeout,
        )
        seen = set()
        probe: tuple[Passage, list[float]] | None = None
        for snapshot in found:
            data = snapshot.to_dict()
            passage = expected[snapshot.id]
            if data is None or any(data.get(key) != getattr(passage, key) for key in (
                "owner_id", "document_id", "attempt_id", "embedding_model"
            )):
                raise unavailable()
            vector = data.get("embedding")
            if not isinstance(vector, Vector):
                raise unavailable()
            values = list(vector)
            if len(values) != 384 or not all(map(isfinite, values)):
                raise unavailable()
            if probe is None and any(values):
                probe = passage, values
            seen.add(snapshot.id)
        if seen != expected.keys():
            raise unavailable()
        if probe is not None:
            passage, values = probe
            owner = Actor(id=passage.owner_id, token="")
            if not self.retrieve(owner, values, passage.embedding_model, [passage.attempt_id], 1):
                raise unavailable()

    def retrieve(
        self, owner: Actor, vector: list[float], model: str, attempt_ids: list[str], limit: int
    ) -> list[Passage]:
        if not any(vector):
            return []
        query = (
            self.client.collection("chunks")
            .where(filter=FieldFilter("owner_id", "==", owner.id))
            .where(filter=FieldFilter("embedding_model", "==", model))
        )
        matches = []
        for attempts in batched(attempt_ids, 30):
            nearest = cast(
                VectorQuery,
                query.where(filter=FieldFilter("attempt_id", "in", attempts)).find_nearest(
                    vector_field="embedding",
                    query_vector=Vector(vector),
                    distance_measure=DistanceMeasure.COSINE,
                    distance_result_field="distance",
                    limit=limit,
                ),
            )
            for item in nearest.get(timeout=self.timeout):
                record = item.to_dict() or {}
                distance = record.get("distance")
                if isinstance(distance, (int, float)) and isfinite(distance):
                    matches.append(Passage.model_validate({**record, "id": item.id, "score": 1 - distance}))
        return sorted(matches, key=lambda item: (-item.score, item.id))[:limit]

    def remove_passages(self, owner: Actor, document_id: str, attempt_id: str | None = None) -> None:
        query = (
            self.client.collection("chunks")
            .where(filter=FieldFilter("owner_id", "==", owner.id))
            .where(filter=FieldFilter("document_id", "==", document_id))
        )
        if attempt_id is not None:
            query = query.where(filter=FieldFilter("attempt_id", "==", attempt_id))
        for _ in range(25):
            matches = query.select([]).limit(50).get(timeout=self.timeout)
            if not matches:
                return
            batch = self.client.batch()
            for match in matches:
                batch.delete(match.reference)
            batch.commit(timeout=self.timeout)
        raise unavailable()
