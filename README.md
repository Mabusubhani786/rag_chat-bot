# rag_chat-bot

AI-powered **Retrieval-Augmented Generation (RAG)** chatbot that lets users upload documents (**PDF / DOCX / TXT**) and ask questions in natural language. The system parses and chunks documents, embeds them for semantic search, stores the vectors in Chroma, retrieves the most relevant chunks for each question, and generates context-aware answers with the Gemini LLM — grounding every response in the uploaded files to reduce hallucinations and improve reliability.

## Features

- Upload **PDF, DOCX, and TXT** documents
- **Automatic processing** on upload — no button click needed (with a hover tooltip on the uploader)
- Automatic parsing and chunking (with overlap)
- Semantic embeddings via Hugging Face `BAAI/bge-small-en-v1.5`
- Persistent Chroma vector database, isolated per session
- Top-k relevance retrieval for each question
- Context-grounded answers, with source snippets for every response
- Interactive Streamlit chat with **conversation history**
- Black-and-white **dark UI** theme (black background, white text)
- **Persistent sessions** — sessions, uploaded files, and conversations are stored in **SQLite** and survive backend restarts
- Anti-hallucination guard (answers only from provided context)
- REST API with auto-generated **Swagger UI** (`/docs`)

## Tech Stack

| Layer                     | Technology                                                |
| ------------------------- | --------------------------------------------------------- |
| Language                  | Python 3.10+                                              |
| Backend                   | FastAPI (REST + Swagger)                                  |
| AI framework              | LangChain                                                 |
| Frontend                  | Streamlit                                                 |
| LLM                       | Google AI Studio API — Gemini (`gemini-2.5-flash`)        |
| Embeddings                | Hugging Face —`BAAI/bge-small-en-v1.5`                    |
| Vector database           | Chroma (persistent)                                       |
| Session / history storage | SQLite (built into Python) via`app/session_store.py`      |
| Document parsing          | pypdf (PDF), python-docx (DOCX), native (TXT)             |
| Chunking                  | `RecursiveCharacterTextSplitter` (~500 chars, 50 overlap) |
| Config / env              | python-dotenv, virtual environment                        |
| Version control           | Git / GitHub                                              |

## End-to-End Flow

```
        ┌────────────────────────────────────────────────────────────┐
        │                       STREAMLIT UI                       │
        │        streamlit_app/app.py  (auto-upload + chat UI)      │
        └───────────────┬──────────────────────────────┬────────────┘
                        │  POST /api/documents/upload  │  POST /api/chat
                        ▼                              ▼
        ┌────────────────────────────────────────────────────────────┐
        │                    FASTAPI BACKEND (app/)                 │
        │                                                            │
        │  Ingestion                         Query                  │
        │  ─────────                         ───────                 │
        │  save file (docs/<session_id>/)    embed question          │
        │  parser ──► chunker ──► embedder   retriever (top-k=4)     │
        │        │                              │                    │
        │        ▼                              ▼                    │
        │  Chroma (data/chroma/)  ◄──►  RAG chain (grounding)        │
        │  per-session collection              │                     │
        │        ▲                              ▼                    │
        │  SQLite (data/ragchat.db)     Gemini LLM (gemini-2.5-flash)│
        │  sessions · files · history           │                    │
        └───────────────────────────────────────┼────────────────────┘
                                                ▼
                                  Answer + source snippets
                                  (cited from uploaded docs)
```

The full journey:

1. **Upload** — the UI posts a multipart file to `/api/documents/upload`; the file is saved to `docs/<session_id>/`.
2. **Parse** — `app/ingestion/parser.py` extracts text by extension (`pypdf` for PDF, `python-docx` for DOCX, native for TXT).
3. **Chunk** — `app/ingestion/chunker.py` splits text into overlapping segments (~500 chars, 50 overlap).
4. **Embed & store** — `BAAI/bge-small-en-v1.5` maps each chunk to a vector; `app/db/vectorstore.py` writes them to the session's Chroma collection with `{filename, chunk_index}` metadata.
5. **Ask** — the UI posts `{session_id, question, history}` to `/api/chat`.
6. **Retrieve** — `app/rag/retriever.py` embeds the question and runs top-k (k=4) similarity search on the session collection.
7. **Generate** — `app/rag/chain.py` injects the retrieved chunks + conversation history into a strict grounding prompt for Gemini, which answers only from context and cites sources.
8. **Respond** — `/api/chat` returns `{answer, sources}`; the UI renders the answer with expandable source snippets and persists the turn to SQLite.

## Project Structure

```
rag_chat-bot/
├── PRD/                     # product requirements (core_idea.txt)
├── PLAN.md                  # end-to-end implementation plan
├── e2e/                     # plan + documentation (PLAN.md, README.md)
├── requirements.txt
├── .env.example             # API key template (do NOT commit real .env)
├── app/                     # FastAPI backend
│   ├── main.py              # app, CORS, router mount, /docs
│   ├── config.py            # settings from .env (key, models, chunk/top-k)
│   ├── schemas.py           # Pydantic models
│   ├── session_store.py     # SQLite-backed sessions, files, history
│   ├── ingestion/           # parser (PDF/DOCX/TXT), chunker, embedder
│   ├── db/vectorstore.py    # persistent Chroma, per-session collections
│   ├── rag/                 # llm factory, retriever, grounding chain
│   └── api/routes.py        # REST endpoints
├── streamlit_app/app.py     # Streamlit frontend (auto-upload + dark UI)
├── package.json             # npm wrapper scripts (setup/api/ui/...)
├── .streamlit/config.toml   # dark theme + headless server settings
├── data/chroma/             # persisted vectors (gitignored)
├── data/ragchat.db          # SQLite sessions/messages (gitignored)
└── docs/                    # uploaded documents (gitignored)
```

## Configuration

All settings come from `.env` (loaded by `app/config.py`) and are overridable:

| Variable                       | Default                  | Description                             |
| ------------------------------ | ------------------------ | --------------------------------------- |
| `GOOGLE_API_KEY`               | —                        | Google AI Studio API key (primary)      |
| `GOOGLE_GENERATIVE_AI_API_KEY` | —                        | Fallback alias for the same key         |
| `LLM_MODEL`                    | `gemini-2.5-flash`       | Gemini model used for generation        |
| `EMBEDDING_MODEL`              | `BAAI/bge-small-en-v1.5` | Hugging Face embedding model            |
| `CHUNK_SIZE`                   | `500`                    | Chunk size for the text splitter        |
| `CHUNK_OVERLAP`                | `50`                     | Overlap between chunks                  |
| `TOP_K`                        | `4`                      | Number of retrieved chunks per question |
| `API_BASE`                     | `http://localhost:8000`  | Backend URL the Streamlit UI calls      |

## API Endpoints

| Method | Path                          | Description                                  |
| ------ | ----------------------------- | -------------------------------------------- |
| POST   | `/api/session`                | Create a new session                         |
| GET    | `/api/sessions`               | List session IDs (persisted)                 |
| GET    | `/api/session/{id}`           | Get a session's files + conversation history |
| POST   | `/api/documents/upload`       | Upload a file (multipart)                    |
| GET    | `/api/documents/{session_id}` | List uploaded files                          |
| POST   | `/api/chat`                   | Ask a question (JSON)                        |
| GET    | `/health`                     | Health check                                 |

Error semantics: unknown session → 404; unsupported/empty file → 400; chat before upload → 400; missing API key → 500; LLM provider failure → 502.

Interactive documentation: http://localhost:8000/docs

## Setup

### Prerequisites

- Python **3.10** (the dependency pins target macOS x86_64 + Python 3.10)
- Node.js / npm (only needed for the npm wrapper commands)
- A **Google AI Studio** API key

### Create the virtual environment and install

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure the API key

```bash
cp .env.example .env
```

Then edit `.env` and set your key. Either variable is read:

```dotenv
GOOGLE_API_KEY=your_key_here
# or
GOOGLE_GENERATIVE_AI_API_KEY=your_key_here
```

> ⚠️ Never overwrite your real `.env` with `.env.example` — it will wipe your key.

## Persistence (SQLite)

Sessions, uploaded-file indexes, and chat conversations are stored in **`data/ragchat.db`** (SQLite, no extra dependencies). The vector embeddings live in **`data/chroma/`**. Both survive backend restarts, so you can resume a previous session and its conversation:

```bash
curl -s http://localhost:8000/api/sessions                      # all session IDs
curl -s http://localhost:8000/api/session/<session_id>          # files + history
curl -s -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"<session_id>","question":"Ask again...","history":[]}'
```

## How to run

### One-time setup

```bash
npm run setup              # creates .venv and installs requirements
cp .env.example .env       # or: npm run env
# edit .env and set GOOGLE_API_KEY=your_key_here
```

### Run (two terminals)

```bash
npm run api    # Terminal 1 - backend on :8000 (Swagger /docs)
npm run ui     # Terminal 2 - Streamlit frontend on :8501
```

### Without npm (direct commands)

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000    # Terminal 1 - backend
streamlit run streamlit_app/app.py --server.port 8501   # Terminal 2 - frontend
```

### Convenience aliases

| Command                              | Does                                                   |
| ------------------------------------ | ------------------------------------------------------ |
| `npm run setup`                      | create venv + install deps                             |
| `npm run env`                        | create`.env` if missing (won't overwrite existing key) |
| `npm run api`                        | start FastAPI backend (:8000)                          |
| `npm run ui`                         | start Streamlit frontend (:8501)                       |
| `npm run back:start` / `front:start` | explicit backend / frontend                            |
| `npm run dev`                        | start just the backend                                 |

- Backend + Swagger UI: http://localhost:8000/docs
- Streamlit app: http://localhost:8501
- The UI is themed black-and-white; after the first launch use a hard refresh (**Cmd/Ctrl+Shift+R**) so the theme cache clears.

## How it works

1. **Upload** a document → the file is saved and parsed to text (per file type).
2. **Chunk** the text into overlapping segments (~500 chars, 50 overlap).
3. **Embed** each chunk with `BAAI/bge-small-en-v1.5` and store it in a session-scoped Chroma collection.
4. **Ask** a question — the query is embedded and matched via top-k similarity search (k=4).
5. **Generate** — the retrieved chunks + conversation history are injected into a grounded prompt for Gemini, which answers strictly from the context and cites the source files.

## Notes

- The first run downloads the embedding model (~133MB) into the Hugging Face cache.
- Dependency pins (`torch==2.2.2`, `transformers<5`, `numpy<2`) exist because macOS x86_64 + Python 3.10 only ships torch up to 2.2.2; `unstructured` was swapped for `python-docx` to avoid a broken `llvmlite` build, and PDF parsing uses `pypdf`.
- See [e2e/README.md](e2e/README.md) for the full implementation plan, architecture, and decisions, and [PLAN.md](PLAN.md) for the end-to-end build plan.
