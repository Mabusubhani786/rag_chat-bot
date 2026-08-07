import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Settings:
    google_api_key: str = os.getenv(
        "GOOGLE_API_KEY",
        os.getenv("GOOGLE_GENERATIVE_AI_API_KEY", ""),
    )
    chroma_dir: Path = BASE_DIR / "data" / "chroma"
    db_path: Path = BASE_DIR / "data" / "ragchat.db"
    docs_dir: Path = BASE_DIR / "docs"
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    llm_model: str = os.getenv("LLM_MODEL", "gemini-2.5-flash")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "500"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "50"))
    top_k: int = int(os.getenv("TOP_K", "4"))
    allowed_extensions: tuple = (".pdf", ".docx", ".txt")


settings = Settings()
