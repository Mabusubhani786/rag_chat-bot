# RAG Document Chatbot — End-to-End Implementation Plan

## 1. Overview

Build an AI-powered Retrieval-Augmented Generation (RAG) chatbot where users upload documents (PDF/DOCX/TXT) and ask natural-language questions. The system ingests and chunks documents, generates embeddings (Hugging Face `BAAI/bge-small-en-v1.5`), stores them in a persistent Chroma vector DB, retrieves the most relevant chunks via semantic search, and answers using Google AI Studio (Gemini) grounded strictly in that context — reducing hallucinations.

## 2. Architecture

```
Streamlit UI (streamlit_app/app.py)
        │  HTTP/REST (requests)
        ▼
FastAPI Backend (app/main.py + app/api/routes.py)
        │
        ├── Session Store ─────────────┐
        │                              │ session_id → [collection, docs, history]
        ▼                              ▼
  Ingestion ───────────► Chroma (data/chroma, per-session collection)
  (parser → chunker → embedder)
        ▲                              │
        │  upload path                 ▼
  Uploaded files          Retriever (top-k)
  (data/uploads)                      │
                               Gemini LLM (rag/chain.py)
                               │
   Context-Aware Answer + Sources ◄──┘
```

## 3. Project Structure

```
rag_chat-bot/
├── PRD/
├── PLAN.md
├── requirements.txt
├── .env.example
├── .env                          # secrets (gitignored)
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI app, CORS, routers, /docs
│   ├── config.py                 # loads .env, exposes Settings
│   ├── schemas.py                # Pydantic models
│   ├── session_store.py          # per-session collection + file + history tracking
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── parser.py             # PDF (PyPDF2) / DOCX, TXT (unstructured) → text
│   │   ├── chunker.py            # RecursiveCharacterTextSplitter
│   │   └── embedder.py           # HuggingFaceEmbeddings BAAI/bge-small-en-v1.5
│   ├── db/
│   │   ├── __init__.py
│   │   └── vectorstore.py        # persistent Chroma, per-session collections
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── retriever.py          # similarity search top-k
│   │   └── chain.py              # LangChain RAG chain, grounding, sources
│   └── api/
│       ├── __init__.py
│       └── routes.py             # /api/session, /api/documents*, /api/chat
├── streamlit_app/
│   └── app.py                    # upload + chat UI calling backend
├── data/
│   └── chroma/                   # persisted vectors (gitignored)
└── docs/                         # uploaded documents (gitignored)
```

## 4. Data Flow

**Ingestion (upload path)**
1. Upload multipart file + session_id.
2. File saved to `docs/<session_id>/`.
3. `parser.py` extracts text by extension (PDF → PyPDF2; DOCX/TXT → unstructured).
4. `chunker.py` splits into overlapping chunks (~500 chars, 50 overlap).
5. `embedder.py` maps chunks → `BAAI/bge-small-en-v1.5` vectors.
6. `vectorstore.py` writes to session collection with metadata `{filename, chunk_index}`.

**Query path**
1. `POST /api/chat` with `{session_id, question, history}`.
2. `retriever.py` similarity search (k=4) on session collection.
3. `chain.py` builds grounding prompt (answer only from context, cite sources, admit absence).
4. Gemini generates the answer; response: `{answer, sources}`.

## 5. API Endpoints (Swagger at `/docs`)

| Method | Path | Body / Params | Returns |
|---|---|---|---|
| POST | `/api/session` | — | `session_id` |
| GET | `/api/session/{id}` | — | session info, files, history |
| POST | `/api/documents/upload` | multipart file, session_id | upload status, chunk count |
| GET | `/api/documents/{session_id}` | — | list of files |
| POST | `/api/chat` | JSON `{session_id, question, history}` | `{answer, sources}` |

Unknown session → 404. Chat before upload → 400.

## 6. Steps

1. Scaffold (dirs, requirements, .gitignore, .env.example, config, schemas).
2. Session store.
3. Ingestion (parser, chunker, embedder).
4. Chroma vector store.
5. RAG (retriever + chain).
6. FastAPI routes + main app.
7. Streamlit UI.
8. End-to-end smoke test (all three doc types).
9. README.

## 7. Setup

- `python -m venv .venv && source .venv/bin/activate`
- `pip install -r requirements.txt`
- Set `GOOGLE_API_KEY` in `.env`
- Backend: `uvicorn app.main:app --reload`
- Frontend: `streamlit run streamlit_app/app.py`
- Swagger: `http://localhost:8000/docs`

## 8. Dependencies

`fastapi`, `uvicorn[standard]`, `python-multipart`, `python-dotenv`, `langchain`, `langchain-google-genai`, `chromadb`, `sentence-transformers`, `pypdf`, `unstructured`, `pydantic`, `requests`, `streamlit`

## 9. Risks & Mitigations

- `unstructured` heavy deps → lazy import, runtime validation.
- Initial model download (~133MB) → first-run only.
- Hallucinations → strict grounding + source citations + admitted "not in docs".
- Missing API key → clear startup error.

## 10. Acceptance Criteria

- PDF, DOCX, TXT all upload and are answerable.
- Every answer returns ≥1 source snippet.
- Conversational context preserved through history.
- Out-of-scope questions receive an "info not in documents" response.