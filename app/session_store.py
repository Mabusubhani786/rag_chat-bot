import threading
import uuid
from dataclasses import dataclass, field

from app.schemas import ChatMessage


@dataclass
class Session:
    session_id: str
    collection_name: str
    files: set[str] = field(default_factory=set)
    history: list[ChatMessage] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self) -> Session:
        with self._lock:
            session_id = uuid.uuid4().hex
            session = Session(
                session_id=session_id,
                collection_name=f"session_{session_id}",
            )
            self._sessions[session_id] = session
            return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self._sessions.get(session_id)

    def require(self, session_id: str) -> Session:
        session = self.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return session

    def add_file(self, session_id: str, filename: str) -> None:
        with self._lock:
            self._sessions[session_id].files.add(filename)

    def add_message(self, session_id: str, message: ChatMessage) -> None:
        with self._lock:
            self._sessions[session_id].history.append(message)


session_store = SessionStore()
