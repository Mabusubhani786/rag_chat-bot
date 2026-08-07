import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import settings
from app.db.vectorstore import get_vectorstore
from app.ingestion.chunker import split_text
from app.ingestion.parser import UnsupportedFormatError, extract_text
from app.schemas import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    DocumentListResponse,
    DocumentInfo,
    SessionDetailResponse,
    SessionListResponse,
    SessionResponse,
    UploadResponse,
)
from app.rag.chain import answer_question
from app.session_store import session_store

router = APIRouter(prefix="/api")


def _session_dir(session_id: str) -> Path:
    return settings.docs_dir / session_id


@router.post("/session", response_model=SessionResponse)
def create_session():
    session = session_store.create()
    return SessionResponse(session_id=session.session_id)


@router.get("/sessions", response_model=SessionListResponse)
def list_sessions():
    return SessionListResponse(sessions=session_store.list_sessions())


@router.get("/session/{session_id}", response_model=SessionDetailResponse)
def get_session(session_id: str):
    session = session_store.require(session_id)
    return SessionDetailResponse(
        session_id=session.session_id,
        files=sorted(session.files),
        history=session.history,
    )


@router.post("/documents/upload", response_model=UploadResponse)
async def upload_document(session_id: str = ..., file: UploadFile = File(...)):
    session = session_store.require(session_id)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    session_dir = _session_dir(session_id)
    session_dir.mkdir(parents=True, exist_ok=True)
    file_path = session_dir / (file.filename or "upload")

    with file_path.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        text = extract_text(file_path)
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not text.strip():
        raise HTTPException(status_code=400, detail="No extractable text found in file.")

    chunks = split_text(text)
    metadatas = [
        {"filename": file.filename or "upload", "chunk_index": i}
        for i in range(len(chunks))
    ]

    get_vectorstore(session.collection_name).add_texts(
        texts=chunks,
        metadatas=metadatas,
    )

    session_store.add_file(session_id, file.filename or "upload")
    return UploadResponse(
        session_id=session_id,
        filename=file.filename or "upload",
        chunk_count=len(chunks),
    )


@router.get("/documents/{session_id}", response_model=DocumentListResponse)
def list_documents(session_id: str):
    session = session_store.require(session_id)
    return DocumentListResponse(
        session_id=session_id,
        documents=[DocumentInfo(filename=f) for f in sorted(session.files)],
    )


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    session = session_store.require(request.session_id)
    if not session.files:
        raise HTTPException(
            status_code=400, detail="Upload at least one document before asking questions."
        )

    history = [(m.role, m.content) for m in request.history]
    try:
        answer, sources = answer_question(
            collection_name=session.collection_name,
            question=request.question,
            history=history,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:  # noqa: BLE001 - surface provider errors cleanly
        raise HTTPException(
            status_code=502,
            detail=f"LLM provider error: {exc}",
        )

    session_store.add_message(
        session_id=request.session_id,
        message=ChatMessage(role="user", content=request.question),
    )
    session_store.add_message(
        session_id=request.session_id,
        message=ChatMessage(role="assistant", content=answer),
    )

    return ChatResponse(answer=answer, sources=sources)
