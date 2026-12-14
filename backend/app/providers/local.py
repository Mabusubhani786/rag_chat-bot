"""SQLite and deterministic model adapters for local development."""

import hashlib
import json
import math
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from datetime import datetime
from hmac import compare_digest
from time import time

from app.core.config import Settings
from app.core.errors import AppError, missing, unavailable
from app.modules.notifications import document_notification
from app.providers.contracts import (
    FileInfo,
    Quote,
    QuoteSelection,
    Record,
    RecordT,
    add_attachment,
    row_fields,
    table_for,
)
from app.schemas import Actor, Conversation, Document, Job, Notification, Passage, Turn, now

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    kind TEXT NOT NULL, id TEXT NOT NULL, owner_id TEXT NOT NULL,
    scope TEXT, status TEXT, due INTEGER, revision INTEGER,
    created_at TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind, id)
);
CREATE INDEX IF NOT EXISTS owner_records ON records(kind, owner_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS scoped_records ON records(kind, owner_id, scope, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS pending_records ON records(kind, status, due);
CREATE TABLE IF NOT EXISTS files (
    id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, filename TEXT NOT NULL, contents BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS passages (
    id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, document_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL, model TEXT NOT NULL, payload TEXT NOT NULL, vector TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS owner_passages ON passages(owner_id, document_id, model, attempt_id);
PRAGMA user_version = 1;
"""
STOP_WORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "about",
        "can",
        "could",
        "did",
        "do",
        "does",
        "for",
        "how",
        "i",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "would",
    ]
)


class LocalPlatform:
    """Keep local originals, metadata, and vectors private in one SQLite file."""

    def __init__(self, settings: Settings) -> None:
        self.path = settings.local_db
        self.tokens = {owner: secret.get_secret_value() for owner, secret in settings.local_tokens.items()}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if version not in (0, 1):
                raise RuntimeError("Unsupported local database schema version")
            connection.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a bounded connection and close it after the transaction."""
        with closing(sqlite3.connect(self.path, timeout=5)) as connection, connection:
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection

    def ready(self) -> None:
        with self.connect() as connection:
            connection.execute("SELECT 1").fetchone()

    def authenticate(self, token: str) -> Actor:
        for owner, expected in self.tokens.items():
            if compare_digest(token.encode(), expected.encode()):
                return Actor(id=owner, token=token)
        raise AppError(401, "unauthorized", "Invalid or expired access token.")

    def get(self, item_type: type[RecordT], owner: Actor, item_id: str) -> RecordT | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT payload FROM records WHERE kind=? AND owner_id=? AND id=?",
                (table_for(item_type), owner.id, item_id),
            ).fetchone()
        return item_type.model_validate_json(row[0]) if row else None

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
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT payload FROM records WHERE kind=? AND owner_id=?
                   AND (? IS NULL OR scope=?) AND (? IS NULL OR status=?)
                   AND (status IS NULL OR status!='deleted')
                   ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?""",
                (table_for(item_type), owner.id, scope, scope, status, status, limit, offset),
            ).fetchall()
        return [item_type.model_validate_json(row[0]) for row in rows]

    @staticmethod
    def insert(connection: sqlite3.Connection, item: Record) -> bool:
        """Create a stable record exactly once."""
        fields = row_fields(item)
        cursor = connection.execute(
            """INSERT INTO records(kind,id,owner_id,scope,status,due,revision,created_at,payload)
               VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(kind,id) DO NOTHING""",
            (
                table_for(type(item)),
                item.id,
                item.owner_id,
                fields.get("scope"),
                fields.get("status"),
                fields.get("due"),
                item.revision if isinstance(item, Document) else None,
                item.created_at.isoformat(),
                fields["payload"],
            ),
        )
        return cursor.rowcount == 1

    def create(self, item: Record) -> bool:
        with self.connect() as connection:
            if isinstance(item, Turn):
                connection.execute("BEGIN IMMEDIATE")
                parent = connection.execute(
                    "SELECT 1 FROM records WHERE kind='conversations' AND id=? AND owner_id=?",
                    (item.conversation_id, item.owner_id),
                ).fetchone()
                if parent is None:
                    raise missing()
            return self.insert(connection, item)

    def delete_conversation(self, owner: Actor, identifier: str) -> None:
        with self.connect() as connection:
            deleted = connection.execute(
                "DELETE FROM records WHERE kind='conversations' AND owner_id=? AND id=?", (owner.id, identifier)
            )
            if deleted.rowcount == 0:
                raise missing()
            connection.execute(
                "DELETE FROM records WHERE kind='messages' AND owner_id=? AND scope=?", (owner.id, identifier)
            )

    def notifications(self, owner: Actor, limit: int, offset: int = 0) -> list[Notification]:
        return self.list_records(Notification, owner, limit=limit, offset=offset)

    def unread_count(self, owner: Actor) -> int:
        with self.connect() as connection:
            return int(connection.execute(
                """SELECT count(*) FROM records WHERE kind='notifications' AND owner_id=?
                   AND json_extract(payload,'$.read_at') IS NULL""",
                (owner.id,),
            ).fetchone()[0])

    def mark_read(self, owner: Actor, identifier: str) -> Notification:
        with self.connect() as connection:
            row = connection.execute(
                """UPDATE records SET payload=json_set(payload,'$.read_at',
                   coalesce(json_extract(payload,'$.read_at'),?))
                   WHERE kind='notifications' AND owner_id=? AND id=? RETURNING payload""",
                (now().isoformat(), owner.id, identifier),
            ).fetchone()
        if row is None:
            raise missing()
        return Notification.model_validate_json(row[0])

    def mark_all_read(self, owner: Actor) -> None:
        with self.connect() as connection:
            connection.execute(
                """UPDATE records SET payload=json_set(payload,'$.read_at',?)
                   WHERE kind='notifications' AND owner_id=? AND json_extract(payload,'$.read_at') IS NULL""",
                (now().isoformat(), owner.id),
            )

    def maintain(self, conversation_cutoff: datetime | None, notification_cutoff: datetime) -> None:
        if conversation_cutoff is not None:
            with self.connect() as connection:
                expired = connection.execute(
                    "SELECT owner_id,id FROM records WHERE kind='conversations' AND created_at<=? LIMIT 20",
                    (conversation_cutoff.isoformat(),),
                ).fetchall()
            for owner_id, identifier in expired:
                try:
                    self.delete_conversation(Actor(id=owner_id, token=""), identifier)
                except AppError as error:
                    if error.status != 404:
                        raise
        with self.connect() as connection:
            connection.execute(
                """DELETE FROM records WHERE kind='notifications' AND id IN
                   (SELECT id FROM records WHERE kind='notifications' AND created_at<=? LIMIT 100)""",
                (notification_cutoff.isoformat(),),
            )

    def transition(self, document: Document, job: Job) -> bool:
        with self.connect() as connection:
            if document.revision == 0:
                if not self.insert(connection, document):
                    return False
                if document.conversation_id is not None:
                    row = connection.execute(
                        "SELECT payload FROM records WHERE kind='conversations' AND id=? AND owner_id=?",
                        (document.conversation_id, document.owner_id),
                    ).fetchone()
                    parent = Conversation.model_validate_json(row[0]) if row else None
                    updated = add_attachment(parent, document)
                    connection.execute(
                        "UPDATE records SET payload=? WHERE kind='conversations' AND id=? AND owner_id=?",
                        (updated.model_dump_json(), updated.id, updated.owner_id),
                    )
                if not self.insert(connection, job):
                    raise RuntimeError("Duplicate document revision")
                return True
            cursor = connection.execute(
                """UPDATE records SET status=?,due=?,revision=?,payload=?
                   WHERE kind='documents' AND id=? AND owner_id=? AND revision=?
                   AND (? != 'ready' OR (status='processing' AND due>?))""",
                (
                    document.status,
                    document.due,
                    document.revision,
                    document.model_dump_json(),
                    document.id,
                    document.owner_id,
                    document.revision - 1,
                    document.status,
                    int(time()),
                ),
            )
            if cursor.rowcount != 1:
                return False
            if not self.insert(connection, job):
                raise RuntimeError("Duplicate document revision")
            notification = document_notification(job)
            if notification is not None:
                self.insert(connection, notification)
        return True

    def pending(self, deadline: int) -> list[Document]:
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT payload FROM records WHERE kind='documents'
                   AND status IN ('queued','processing','deleting') AND due<=?
                   ORDER BY due,id LIMIT 20""",
                (deadline,),
            ).fetchall()
        return [Document.model_validate_json(row[0]) for row in rows]

    def file_info(self, owner: Actor, file_id: str) -> FileInfo:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT filename,length(contents) FROM files WHERE owner_id=? AND id=?", (owner.id, file_id)
            ).fetchone()
        if row is None:
            raise missing()
        return FileInfo(name=row[0], size=row[1])

    def put_file(self, owner: Actor, file_id: str, name: str, data: bytes) -> None:
        with self.connect() as connection:
            connection.execute("INSERT INTO files VALUES (?,?,?,?)", (file_id, owner.id, name, data))

    def read_file(self, owner: Actor, file_id: str) -> bytes:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT contents FROM files WHERE owner_id=? AND id=?", (owner.id, file_id)
            ).fetchone()
        if row is None:
            raise missing()
        return bytes(row[0])

    def remove_file(self, owner: Actor, file_id: str) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM files WHERE owner_id=? AND id=?", (owner.id, file_id))

    def index(self, passages: Sequence[Passage], vectors: Sequence[list[float]]) -> None:
        with self.connect() as connection:
            if not passages:
                return
            passage = passages[0]
            connection.execute("BEGIN IMMEDIATE")
            active = connection.execute(
                """SELECT 1 FROM records WHERE kind='documents' AND id=? AND owner_id=?
                   AND status='processing' AND due>? AND json_extract(payload,'$.attempt_id')=?""",
                (passage.document_id, passage.owner_id, int(time()), passage.attempt_id),
            ).fetchone()
            if active is None:
                raise unavailable()
            connection.executemany(
                "INSERT INTO passages VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",
                [
                    (
                        p.id,
                        p.owner_id,
                        p.document_id,
                        p.attempt_id,
                        p.embedding_model,
                        p.model_dump_json(),
                        json.dumps(v),
                    )
                    for p, v in zip(passages, vectors, strict=True)
                ],
            )

    def verify_index(self, passages: Sequence[Passage]) -> None:
        with self.connect() as connection:
            found = connection.execute(
                "SELECT id FROM passages WHERE id IN (SELECT value FROM json_each(?))",
                (json.dumps([passage.id for passage in passages]),),
            ).fetchall()
        if {row[0] for row in found} != {passage.id for passage in passages}:
            raise unavailable()

    def retrieve(
        self, owner: Actor, vector: list[float], model: str, attempt_ids: list[str], limit: int
    ) -> list[Passage]:
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT p.payload,p.vector FROM passages p JOIN records d ON d.kind='documents'
                   AND d.owner_id=p.owner_id AND d.id=p.document_id AND d.status='ready'
                   WHERE p.owner_id=? AND p.model=? AND p.attempt_id IN (SELECT value FROM json_each(?))
                   AND p.attempt_id=json_extract(d.payload,'$.attempt_id')""",
                (owner.id, model, json.dumps(attempt_ids)),
            ).fetchall()
        scored = [
            Passage.model_validate_json(payload).model_copy(
                update={"score": sum(x * y for x, y in zip(vector, json.loads(embedding), strict=True))}
            )
            for payload, embedding in rows
        ]
        return sorted(scored, key=lambda passage: (-passage.score, passage.id))[:limit]

    def remove_passages(self, owner: Actor, document_id: str, attempt_id: str | None = None) -> None:
        with self.connect() as connection:
            connection.execute(
                "DELETE FROM passages WHERE owner_id=? AND document_id=? AND (? IS NULL OR attempt_id=?)",
                (owner.id, document_id, attempt_id, attempt_id),
            )


def words(text: str) -> set[str]:
    """Find meaningful lexical terms for deterministic local retrieval."""
    return set(re.findall(r"[^\W_]+", text.casefold())) - STOP_WORDS


class LocalModels:
    """Provide reproducible retrieval and verbatim answers without a cloud account."""

    embedding_model = "local-lexical-v1"

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        result: list[list[float]] = []
        for text in texts:
            vector = [0.0] * 384
            for word in words(text):
                slot = int.from_bytes(hashlib.sha256(word.encode()).digest()[:4]) % len(vector)
                vector[slot] += 1
            norm = math.sqrt(sum(value * value for value in vector)) or 1
            result.append([value / norm for value in vector])
        return result

    def select(self, question: str, history: list[str], evidence: list[Passage]) -> QuoteSelection:
        keywords = words(question)
        if len(keywords) < 2 and history:
            keywords |= words(history[-1])
        quotes: list[Quote] = []
        for source, passage in enumerate(evidence, start=1):
            sentences = re.split(r"(?<=[.!?])\s+|\n+", passage.text)
            best_quote = max(sentences, key=lambda line: len(words(line) & keywords), default="").strip()
            if best_quote and words(best_quote) & keywords:
                quotes.append(Quote(source=source, text=best_quote[:1200]))
            if len(quotes) == 3:
                break
        return QuoteSelection(quotes=quotes)
