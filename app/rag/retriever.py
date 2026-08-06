from app.config import settings
from app.db.vectorstore import get_vectorstore


def retrieve(collection_name: str, question: str, k: int | None = None):
    vs = get_vectorstore(collection_name)
    return vs.similarity_search(question, k=k or settings.top_k)
