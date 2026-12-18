"""Server-only configuration for qivo provider connections."""

from pathlib import Path
from typing import Annotated

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

AppwriteEndpoint = Annotated[str, Field(pattern=r"^(?:https://[a-z0-9-]+\.cloud\.appwrite\.io/v1)?$")]
AppwriteDatabaseId = Annotated[str, Field(pattern=r"^(?:[a-zA-Z0-9][a-zA-Z0-9._-]{0,35})?$")]


class Settings(BaseSettings):
    """Load provider credentials from the backend dotenv file or environment."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    appwrite_endpoint: AppwriteEndpoint = ""
    appwrite_project_id: str = ""
    appwrite_api_key: SecretStr = SecretStr("")
    appwrite_database_id: AppwriteDatabaseId = ""
    qivo_consent_version: str = "1"
    qivo_auth_origin: str = ""
    qivo_secure_cookies: bool = True
    smtp_host: str = "smtp.gmail.com"
    smtp_port: Annotated[int, Field(ge=1, le=65535)] = 465
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    cloudinary_url: SecretStr = SecretStr("")
    qivo_llm_url: HttpUrl | None = None
    qivo_llm_model: str = ""
    qivo_llm_api_key: SecretStr = SecretStr("")
    qivo_embedding_url: HttpUrl | None = None
    qivo_embedding_model: str = ""
    qivo_embedding_api_key: SecretStr = SecretStr("")
