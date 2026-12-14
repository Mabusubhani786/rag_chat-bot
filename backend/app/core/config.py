"""Validated configuration for the backend and its cloud integrations."""

import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.schemas import ResourceId

BACKEND_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ENV_FILE = BACKEND_ROOT / ".env" if (BACKEND_ROOT / "pyproject.toml").is_file() else None
MAX_UPLOAD_BYTES = 50 * 1024 * 1024


class Settings(BaseSettings):
    """Load backend settings without inheriting the legacy prototype configuration."""

    model_config = SettingsConfigDict(
        env_prefix="RAG_", env_file=BACKEND_ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )

    mode: Literal["local", "appwrite"] = "local"
    local_db: Path = Path(".runtime/rag.sqlite3")
    local_tokens: dict[ResourceId, SecretStr] = Field(default_factory=dict)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"])
    max_upload_bytes: Annotated[int, Field(ge=1024, le=MAX_UPLOAD_BYTES)] = MAX_UPLOAD_BYTES
    max_pages: Annotated[int, Field(ge=1, le=500)] = 150
    max_chunks: Annotated[int, Field(ge=1, le=1000)] = 400
    parser_timeout: Annotated[int, Field(ge=1, le=120)] = 30
    worker_lease_seconds: Annotated[int, Field(ge=120)] = 900
    worker_poll_seconds: Annotated[float, Field(gt=0)] = 2
    worker_maintenance_seconds: Annotated[float, Field(ge=5, le=3600)] = 60
    relevance_threshold: Annotated[float, Field(ge=0, le=1)] = 0.25
    max_evidence: Annotated[int, Field(ge=1, le=10)] = 5
    provider_timeout: Annotated[float, Field(gt=0, le=120)] = 25
    max_concurrent_chats: Annotated[int, Field(ge=1, le=32)] = 4
    conversation_retention_days: Annotated[int, Field(ge=0, le=3650)] = 0
    notification_retention_days: Annotated[int, Field(ge=1, le=3650)] = 90
    model_provider: Literal["lexical", "vertex"] = "lexical"
    redis_url: SecretStr = SecretStr("")
    redis_key_prefix: Annotated[str, Field(pattern=r"^[a-z0-9:_-]+$")] = "documind"
    rate_window_seconds: Annotated[int, Field(ge=1, le=86400)] = 60
    chat_rate_limit: Annotated[int, Field(ge=1)] = 20
    upload_rate_limit: Annotated[int, Field(ge=1)] = 10
    retry_rate_limit: Annotated[int, Field(ge=1)] = 10
    realtime_max_connections: Annotated[int, Field(ge=1, le=500)] = 50
    realtime_poll_seconds: Annotated[float, Field(ge=0.1, le=15)] = 5

    appwrite_endpoint: Annotated[str, Field(pattern=r"^(?:https://[^/@?#]+/v1/?|)$")] = ""
    appwrite_project_id: str = ""
    appwrite_api_key: SecretStr = SecretStr("")
    appwrite_database_id: ResourceId = "rag"
    appwrite_vectors_database_id: ResourceId = "rag-vectors"
    appwrite_collection_id: ResourceId = "chunks"
    appwrite_bucket_id: ResourceId = "originals"

    firebase_project_id: str = ""
    firebase_storage_bucket: str = ""
    firebase_credentials_file: Path | None = None
    firebase_profiles_enabled: bool = False
    firebase_collections_enabled: bool = False
    originals_provider: Literal["sqlite", "cloud"] = "sqlite"

    clerk_issuer: Annotated[str, Field(pattern=r"^(?:https://[A-Za-z0-9.-]+|)$")] = ""
    clerk_jwt_key: str = ""

    vertex_project: str = ""
    vertex_location: str = ""
    vertex_model: str = ""
    embedding_revision: str = ""
    clamdscan: str = ""

    @model_validator(mode="after")
    def check_configuration(self) -> "Settings":
        """Anchor local storage and require explicit provider settings in Appwrite mode."""
        if BACKEND_ENV_FILE is not None and not self.local_db.is_absolute():
            self.local_db = BACKEND_ROOT / self.local_db
        if bool(self.clerk_issuer) != bool(self.clerk_jwt_key):
            raise ValueError("Set both RAG_CLERK_ISSUER and RAG_CLERK_JWT_KEY to enable Clerk.")
        if self.clerk_issuer and (self.mode == "appwrite" or not self.cors_origins or "*" in self.cors_origins):
            raise ValueError("Clerk requires local mode and explicit frontend origins.")
        if self.firebase_profiles_enabled and not (self.firebase_project_id and self.clerk_issuer):
            raise ValueError("Firestore profiles require a Firebase project and Clerk authentication.")
        if self.firebase_collections_enabled and not self.firebase_profiles_enabled:
            raise ValueError("Firestore workspace collections require Firestore profiles.")
        if self.originals_provider == "cloud" and not (
            self.firebase_collections_enabled and re.fullmatch(r"[A-Za-z0-9._-]+", self.firebase_storage_bucket)
        ):
            raise ValueError("Cloud originals require Firestore workspace collections and a Firebase bucket name.")
        redis_url = self.redis_url.get_secret_value()
        if redis_url and not redis_url.startswith(("redis://", "rediss://", "unix://")):
            raise ValueError("RAG_REDIS_URL must use redis://, rediss://, or unix://")
        if self.mode == "appwrite":
            required = (
                self.appwrite_endpoint,
                self.appwrite_project_id,
                self.appwrite_api_key.get_secret_value(),
            )
            if not all(required):
                raise ValueError("Appwrite mode requires Appwrite settings")
        if self.mode == "appwrite" or self.model_provider == "vertex":
            if not all((self.vertex_project, self.vertex_location, self.vertex_model, self.clamdscan)):
                raise ValueError("Vertex mode requires project, location, model, and ClamAV settings")
            if not re.fullmatch(r"[0-9a-f]{40}", self.embedding_revision):
                raise ValueError("Vertex mode requires a pinned 40-character embedding commit SHA")
        tokens = [token.get_secret_value() for token in self.local_tokens.values()]
        if len(set(tokens)) != len(tokens) or any(
            len(token) < 24 or not token.isascii() or not token.isprintable() or " " in token for token in tokens
        ):
            raise ValueError("Local access tokens must be distinct ASCII strings of at least 24 characters")
        return self
