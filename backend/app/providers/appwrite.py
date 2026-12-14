"""Appwrite REST adapter with request-scoped JWT headers and bounded HTTP calls."""

import json
from collections.abc import Sequence
from contextlib import suppress
from typing import Any, cast

import httpx

from app.core.config import Settings
from app.core.errors import AppError, missing, unavailable
from app.providers.contracts import FileInfo, Record, RecordT, row_fields, table_for
from app.schemas import Actor, Document, Job, Passage


def query(method: str, attribute: str | None = None, values: Sequence[object] | None = None) -> str:
    """Serialize an Appwrite query using the public SDK wire format."""
    data: dict[str, object] = {"method": method}
    if attribute is not None:
        data["attribute"] = attribute
    if values is not None:
        data["values"] = list(values)
    return json.dumps(data, separators=(",", ":"))


class AppwritePlatform:
    """Use the user's JWT for private reads and a scoped service key for protected writes."""

    def __init__(self, settings: Settings, client: httpx.Client) -> None:
        self.settings = settings
        self.client = client
        self.tables = f"/tablesdb/{settings.appwrite_database_id}/tables"
        self.vectors = (
            f"/vectorsdb/{settings.appwrite_vectors_database_id}/collections/{settings.appwrite_collection_id}"
        )
        self.files = f"/storage/buckets/{settings.appwrite_bucket_id}/files"

    def headers(self, actor: Actor | None) -> dict[str, str]:
        """Create headers without mutating shared client state."""
        headers = {"X-Appwrite-Project": self.settings.appwrite_project_id}
        if actor and actor.token:
            headers["X-Appwrite-JWT"] = actor.token
        else:
            headers["X-Appwrite-Key"] = self.settings.appwrite_api_key.get_secret_value()
        return headers

    def call(
        self,
        method: str,
        path: str,
        *,
        actor: Actor | None = None,
        data: object = None,
        queries: list[str] | None = None,
        allowed: tuple[int, ...] = (),
    ) -> httpx.Response:
        """Perform an Appwrite request and map service errors."""
        try:
            response = self.client.request(
                method,
                path,
                headers=self.headers(actor),
                json=data,
                params=[(f"queries[{index}]", value) for index, value in enumerate(queries or [])],
            )
        except httpx.HTTPError as error:
            raise unavailable() from error
        if not response.is_success and response.status_code not in allowed:
            raise unavailable()
        return response

    def ready(self) -> None:
        self.call("GET", f"{self.tables}/documents/rows", queries=[query("limit", values=[1])])
        self.call("GET", self.vectors)

    def authenticate(self, token: str) -> Actor:
        response = self.call("GET", "/account", actor=Actor(id="candidate", token=token), allowed=(401, 403))
        if response.status_code in (401, 403):
            raise AppError(401, "unauthorized", "Invalid or expired access token.")
        return Actor(id=response.json()["$id"], token=token)

    def get(self, item_type: type[RecordT], owner: Actor, item_id: str) -> RecordT | None:
        row = self.call(
            "GET",
            f"{self.tables}/{table_for(item_type)}/rows/{item_id}",
            actor=owner,
            allowed=(401, 403, 404) if owner.token else (404,),
        )
        if not row.is_success:
            return None
        payload = item_type.model_validate_json(row.json()["payload"])
        return payload if payload.id == item_id and payload.owner_id == owner.id else None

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
        filters = [
            query("equal", "owner_id", [owner.id]),
            query("orderDesc", "$createdAt"),
            query("orderDesc", "$id"),
            query("limit", values=[limit]),
            query("offset", values=[offset]),
        ]
        if scope is not None:
            filters.append(query("equal", "scope", [scope]))
        if item_type is Document:
            filters.append(query("equal", "status", [status]) if status else query("notEqual", "status", ["deleted"]))
        result = self.call("GET", f"{self.tables}/{table_for(item_type)}/rows", actor=owner, queries=filters)
        records = [item_type.model_validate_json(row["payload"]) for row in result.json()["rows"]]
        return [record for record in records if record.owner_id == owner.id]

    def insert(self, item: Record, transaction_id: str | None = None) -> bool:
        """Create an owner-readable row while keeping writes behind backend validation."""
        payload: dict[str, object] = {
            "rowId": item.id,
            "data": row_fields(item),
            "permissions": [f'read("user:{item.owner_id}")'],
        }
        if transaction_id is not None:
            payload["transactionId"] = transaction_id
        response = self.call("POST", f"{self.tables}/{table_for(type(item))}/rows", data=payload, allowed=(409,))
        return response.is_success

    def create(self, item: Record) -> bool:
        return self.insert(item)

    def transition(self, document: Document, job: Job) -> bool:
        transactions = "/tablesdb/transactions"
        transaction_id = self.call("POST", transactions, data={"ttl": 60}).json()["$id"]
        transaction = f"{transactions}/{transaction_id}"
        committed = False
        try:
            # Revisions use unique IDs. Concurrent writers stage the same job ID, so only one can commit.
            if not self.insert(job, transaction_id):
                return False
            if document.revision == 0:
                if not self.insert(document, transaction_id):
                    return False
            else:
                path = f"{self.tables}/documents/rows/{document.id}"
                current = self.get(Document, Actor(id=document.owner_id, token=""), document.id)
                if current is None or current.revision != document.revision - 1:
                    return False
                self.call("PATCH", path, data={"data": row_fields(document), "transactionId": transaction_id})
            result = self.call("PATCH", transaction, data={"commit": True}, allowed=(409,))
            committed = result.is_success
            return committed
        finally:
            if not committed:
                # Failed rollbacks also expire with the transaction TTL.
                with suppress(AppError):
                    self.call("PATCH", transaction, data={"rollback": True}, allowed=(404, 409))

    def pending(self, deadline: int) -> list[Document]:
        result = self.call(
            "GET",
            f"{self.tables}/documents/rows",
            queries=[
                query("equal", "status", ["queued", "processing", "deleting"]),
                query("lessThanEqual", "due", [deadline]),
                query("orderAsc", "due"),
                query("limit", values=[20]),
            ],
        )
        return [Document.model_validate_json(row["payload"]) for row in result.json()["rows"]]

    def file_info(self, owner: Actor, file_id: str) -> FileInfo:
        response = self.call(
            "GET", f"{self.files}/{file_id}", actor=owner, allowed=(401, 403, 404) if owner.token else (404,)
        )
        if not response.is_success:
            raise missing()
        file = response.json()
        if set(file["$permissions"]) != {f'read("user:{owner.id}")'}:
            raise AppError(422, "file_permissions", "Upload the file with owner-only read permission.")
        if file["chunksTotal"] != file["chunksUploaded"]:
            raise AppError(409, "upload_incomplete", "The upload is still in progress.")
        return FileInfo(name=file["name"], size=file["sizeOriginal"])

    def put_file(self, owner: Actor, file_id: str, name: str, data: bytes) -> None:
        raise AppError(405, "direct_upload_required", "Upload directly to Appwrite Storage and register the file ID.")

    def read_file(self, owner: Actor, file_id: str) -> bytes:
        self.file_info(owner, file_id)
        try:
            with self.client.stream("GET", f"{self.files}/{file_id}/download", headers=self.headers(owner)) as response:
                response.raise_for_status()
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > self.settings.max_upload_bytes:
                        raise AppError(413, "file_size", "The file exceeds the upload limit.")
                return bytes(data)
        except httpx.HTTPError as error:
            raise unavailable() from error

    def remove_file(self, owner: Actor, file_id: str) -> None:
        try:
            self.file_info(owner, file_id)
        except AppError as error:
            if error.status == 404:
                return
            raise
        self.call("DELETE", f"{self.files}/{file_id}", allowed=(404,))

    def index(self, passages: Sequence[Passage], vectors: Sequence[list[float]]) -> None:
        for passage, vector in zip(passages, vectors, strict=True):
            self.call(
                "PUT",
                f"{self.vectors}/documents/{passage.id}",
                data={
                    "data": {"embeddings": vector, "metadata": passage.model_dump(mode="json", exclude={"score"})},
                    "permissions": [],
                },
            )

    def vector_query(self, filters: list[str]) -> list[dict[str, Any]]:
        """Use body-based queries to avoid URL limits on embeddings."""
        response = self.call("POST", f"{self.vectors}/documents/query", data={"queries": filters, "total": False})
        return cast(list[dict[str, Any]], response.json()["documents"])

    def verify_index(self, passages: Sequence[Passage]) -> None:
        for passage in passages:
            response = self.call("GET", f"{self.vectors}/documents/{passage.id}")
            metadata = response.json().get("metadata", {})
            if metadata.get("owner_id") != passage.owner_id or metadata.get("attempt_id") != passage.attempt_id:
                raise unavailable()

    def retrieve(
        self, owner: Actor, vector: list[float], model: str, attempt_ids: list[str], limit: int
    ) -> list[Passage]:
        rows = self.vector_query(
            [
                query("equal", "metadata.owner_id", [owner.id]),
                query("equal", "metadata.attempt_id", attempt_ids),
                query("equal", "metadata.embedding_model", [model]),
                query("vectorCosine", "embeddings", [[round(value, 6) for value in vector]]),
                query("select", values=["metadata"]),
                query("limit", values=[limit]),
            ]
        )
        return [
            Passage.model_validate({**row["metadata"], "score": 1 - float(row["$distance"])})
            for row in rows
            if row.get("$distance") is not None
        ]

    def remove_passages(self, owner: Actor, document_id: str, attempt_id: str | None = None) -> None:
        filters = [
            query("equal", "metadata.owner_id", [owner.id]),
            query("equal", "metadata.document_id", [document_id]),
            query("limit", values=[50]),
            query("select", values=["metadata"]),
        ]
        if attempt_id:
            filters.append(query("equal", "metadata.attempt_id", [attempt_id]))
        # Bounded cleanup per lease. Failure leaves the document inaccessible and eligible for retry.
        for _ in range(25):
            rows = self.vector_query(filters)
            if not rows:
                return
            for row in rows:
                meta = row["metadata"]
                if (
                    meta["owner_id"] != owner.id
                    or meta["document_id"] != document_id
                    or (attempt_id and meta["attempt_id"] != attempt_id)
                ):
                    raise unavailable()
                self.call("DELETE", f"{self.vectors}/documents/{row['$id']}", allowed=(404,))
        raise unavailable()
