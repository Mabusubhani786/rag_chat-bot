import chromadb
from chromadb.api.client import Client as ChromaClient
from langchain_chroma import Chroma

from app.config import settings
from app.ingestion.embedder import get_embeddings

_client: ChromaClient | None = None


def _get_client() -> ChromaClient:
    global _client
    if _client is None:
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return _client


def get_vectorstore(collection_name: str) -> Chroma:
    return Chroma(
        client=_get_client(),
        collection_name=collection_name,
        embedding_function=get_embeddings(),
    )


def delete_collection(collection_name: str) -> None:
    _get_client().delete_collection(collection_name)
