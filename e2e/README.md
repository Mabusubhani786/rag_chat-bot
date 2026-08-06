# RAG Document Chatbot — Plan & README

AI-powered Retrieval-Augmented Generation (RAG) chatbot. Upload documents (PDF / DOCX / TXT), ask natural-language questions, and get answers grounded in your files — reducing hallucinations by retrieving relevant chunks via semantic search and generating context-aware responses.

## Tech Stack

- **Language:** Python 3.10+
- **Backend:** FastAPI (REST + Swagger UI at `/docs`)
- **AI Framework:** LangChain
- **Frontend:** Streamlit
- **LLM:** Google AI Studio API (Gemini via `langchain-google-genai`)
- **Embeddings:** Hugging Face `BAAI/bge-small-en-v1.5`
- **Vector DB:** Chroma (persistent, per-session collections)
- **Document parsing:** PyPDF2 (PDF) + python-docx (DOCX) + native TXT
- **Config:** `python-dotenv`, virtual environment, Git

## Architecture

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
  (docs/)                            │
                               Gemini LLM (app/rag/chain.py)
                               │
   Context-Aware Answer + Sources ◄──┘
```

## Project Structure

```
rag_chat-bot/
├── e2e/                       # plan + documentation
├── PRD/                       # product requirements
├── requirements.txt
├── .env.example               # GOOGLE_API_KEY template
├── app/
│   ├── main.py                # FastAPI app, CORS, /docs Swagger
│   ├── config.py              # settings loaded from .env
│   ├── schemas.py             # Pydantic models
│   ├── session_store.py       # per-session collection + files + history
│   ├── ingestion/
│   │   ├── parser.py          # PDF / DOCX / TXT → text
│   │   ├── chunker.py         # RecursiveCharacterTextSplitter
│   │   └── embedder.py        # BAAI/bge-small-en-v1.5
│   ├── db/
│   │   └── vectorstore.py     # persistent Chroma, per-session collections
│   ├── rag/
│   │   ├── llm.py             # ChatGoogleGenerativeAI factory
│   │   ├── retriever.py       # similarity search top-k
│   │   └── chain.py           # grounding prompt + answer + sources
│   └── api/
│       └── routes.py          # /api/session, /api/documents*, /api/chat
├── streamlit_app/
│   └── app.py                 # upload + chat UI
├── data/chroma/               # persisted vectors (gitignored)
└── docs/                      # uploaded documents (gitignored)
```

## Setup

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # then set GOOGLE_API_KEY=<your key>
```

## Run

```bash
# Backend (port 8000)
uvicorn app.main:app --reload

# Frontend (Streamlit)
streamlit run streamlit_app/app.py
```

- Swagger UI: http://localhost:8000/docs
- Streamlit app: http://localhost:8501

## API Endpoints

| Method | Path | Body / Params | Returns |
|---|---|---|---|
| POST | `/api/session` | — | `session_id` |
| GET | `/api/session/{id}` | — | session info |
| POST | `/api/documents/upload` | multipart `file`, `session_id` | upload status, chunk count |
| GET | `/api/documents/{session_id}` | — | list of files |
| POST | `/api/chat` | JSON `{session_id, question, history}` | `{answer, sources}` |
| GET | `/health` | — | `{"status": "ok"}` |

Error semantics: unknown session → 404; chat before upload → 400; missing/invalid API key → 500 with clear message.

## Data Flow

**Ingestion:** upload → save to `docs/<session_id>/` → parse by extension → chunk (~500 chars, 50 overlap) → embed → add to the session's Chroma collection with `{filename, chunk_index}` metadata.

**Query:** embed question → top-k similarity search (k=4) → ground the LLM prompt with retrieved chunks + conversation history → Gemini answers strictly from context and cites sources → response includes answer + source snippets.

## Implementation Plan

1. **Scaffold** — dirs, `requirements.txt`, `.gitignore`, `.env.example`, `config.py`, `schemas.py`.
2. **Session store** — in-memory registry: `session_id` → collection name, file set, chat history.
3. **Ingestion** — `parser.py` (PyPDF2 / python-docx / txt), `chunker.py`, `embedder.py`.
4. **Vector store** — persistent Chroma client at `data/chroma`, collection per session.
5. **RAG** — `retriever.py` + `chain.py` with strict grounding prompt and source extraction.
6. **FastAPI routes** — `/api/session`, `/api/documents/upload`, `/api/documents/{id}`, `/api/chat`; CORS; `/docs`.
7. **Streamlit UI** — file uploader, chat with history, source expanders, session management.
8. **End-to-end test** — verified upload + retrieval for PDF, DOCX, TXT through the live API.
9. **README** — this document.

## Notes & Decisions

- **Document parsing:** `unstructured` was replaced with `python-docx` — `unstructured` pulls `numba`/`llvmlite 0.48`, which has no prebuilt wheel for macOS x86_64 + Python 3.10 and fails to build. `python-docx` covers DOCX and TXT natively.
- **Version pins** (macOS x86_64 + Python 3.10): `torch==2.2.2` (last available wheel), `transformers<5` (requires torch≥2.4 otherwise), `numpy<2` (torch 2.2.2 ABI).
- **Anti-hallucination:** the system prompt instructs the model to answer only from provided context, cite the source file, and reply "I couldn't find this information in the uploaded documents" when the answer isn't present.
- **Session scope:** each session owns its Chroma collection, uploaded files, and chat history; sessions are isolated.
- **First run** downloads the embedding model (~133MB) into the Hugging Face cache.
