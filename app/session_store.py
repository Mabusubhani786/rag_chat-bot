import sqlite3
import threading
import uuid
from dataclasses import dataclass, field

from app.config import settings
from app.schemas import ChatMessage

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    session_id      TEXT PRIMARY KEY,
    collection_name TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS files (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    filename   TEXT NOT NULL,
    UNIQUE (session_id, filename)
);
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass
class Session:
    session_id: str
    collection_name: str
    files: set[str] = field(default_factory=set)
    history: list[ChatMessage] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        settings.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(settings.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    def _load(self, session_id: str) -> Session | None:
        row = self._conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        if row is None:
            return None
        files = {
            r["filename"]
            for r in self._conn.execute(
                "SELECT filename FROM files WHERE session_id = ?", (session_id,)
            )
        }
        history = [
            ChatMessage(role=r["role"], content=r["content"])
            for r in self._conn.execute(
                "SELECT role, content FROM messages WHERE session_id = ? "
                "ORDER BY id",
                (session_id,),
            )
        ]
        return Session(
            session_id=row["session_id"],
            collection_name=row["collection_name"],
            files=files,
            history=history,
        )

    def create(self) -> Session:
        with self._lock:
            session_id = uuid.uuid4().hex
            collection_name = f"session_{session_id}"
            self._conn.execute(
                "INSERT INTO sessions (session_id, collection_name) VALUES (?, ?)",
                (session_id, collection_name),
            )
            self._conn.commit()
            return Session(session_id=session_id, collection_name=collection_name)

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self._load(session_id)

    def require(self, session_id: str) -> Session:
        session = self.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return session

    def add_file(self, session_id: str, filename: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO files (session_id, filename) VALUES (?, ?)",
                (session_id, filename),
            )
            self._conn.commit()

    def add_message(self, session_id: str, message: ChatMessage) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, message.role, message.content),
            )
            self._conn.commit()

    def list_sessions(self) -> list[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT session_id FROM sessions ORDER BY created_at DESC"
            ).fetchall()
            return [r["session_id"] for r in rows]


session_store = SessionStore()
