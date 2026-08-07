from pydantic import BaseModel, Field


class SessionResponse(BaseModel):
    session_id: str


class SessionListResponse(BaseModel):
    sessions: list[str]


class UploadResponse(BaseModel):
    session_id: str
    filename: str
    chunk_count: int


class DocumentInfo(BaseModel):
    filename: str


class DocumentListResponse(BaseModel):
    session_id: str
    documents: list[DocumentInfo]


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    session_id: str
    question: str = Field(min_length=1)
    history: list[ChatMessage] = []


class Source(BaseModel):
    filename: str
    text: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


class SessionDetailResponse(BaseModel):
    session_id: str
    files: list[str]
    history: list[ChatMessage]
