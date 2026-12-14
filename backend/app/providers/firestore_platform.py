"""Store workspace records and embeddings in Firestore."""

from collections.abc import Sequence
from itertools import batched
from math import isfinite
from typing import cast

from firebase_admin import firestore
from google.api_core.exceptions import Conflict, GoogleAPIError
from google.cloud.firestore_v1 import Client, FieldFilter, Query, Transaction
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure
from google.cloud.firestore_v1.vector import Vector
from google.cloud.firestore_v1.vector_query import VectorQuery

from app.core.errors import unavailable
from app.providers.contracts import Record, RecordT, table_for
from app.providers.local import LocalPlatform
from app.schemas import Actor, Document, Job, Passage

VISIBLE_STATUSES = ("queued", "processing", "ready", "failed", "deleting")
PENDING_STATUSES = ("queued", "processing", "deleting")


class FirestorePlatform:
    """Use the existing local original-file store until a private bucket is available."""

    def __init__(self, client: Client, originals: LocalPlatform, timeout: float) -> None:
        self.client = client
        self.timeout = timeout
        self.authenticate = originals.authenticate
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
            self.client.collection(table_for(type(item))).document(item.id).create(
                item.model_dump(exclude={"id"}), timeout=self.timeout
            )
        except Conflict:
            return False
        return True

    def transition(self, document: Document, job: Job) -> bool:
        commit = firestore.transactional(self._transition)
        return bool(commit(self.client.transaction(max_attempts=3), document, job))

    def _transition(self, transaction: Transaction, document: Document, job: Job) -> bool:
        reference = self.client.collection("documents").document(document.id)
        current = reference.get(transaction=transaction, timeout=self.timeout).to_dict()
        if document.revision == 0:
            if current is not None:
                return False
            transaction.create(reference, document.model_dump(exclude={"id"}))
        else:
            if current is None or current.get("owner_id") != document.owner_id or (
                current.get("revision") != document.revision - 1
            ):
                return False
            transaction.set(reference, document.model_dump(exclude={"id"}))
        event = self.client.collection("ingestion_jobs").document(job.id)
        transaction.create(event, job.model_dump(exclude={"id"}))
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
        batch = self.client.batch()
        collection = self.client.collection("chunks")
        for passage, embedding in zip(passages, vectors, strict=True):
            batch.set(
                collection.document(passage.id),
                {**passage.model_dump(exclude={"id", "score"}), "embedding": Vector(embedding)},
            )
        batch.commit(timeout=self.timeout)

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
