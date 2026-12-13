# RAG Document Chatbot

## What it does

Upload a PDF, DOCX, or TXT file in Streamlit and ask questions about its contents. The chatbot searches the uploaded documents for relevant passages, sends those passages to Gemini with the question, and displays the answer alongside excerpts and filenames so the user can check the evidence.

## Purpose

Help people find and understand information in their own documents without reading each file from beginning to end. Retrieval-augmented generation (RAG) gives the model relevant passages at answer time. A user can inspect those passages to see whether they support the answer.

## End-to-end flow

1. **Start a session.** Streamlit requests a session from FastAPI. SQLite stores the session and its Chroma collection name.
2. **Upload and index.** FastAPI saves the file, extracts its text, and splits the text into overlapping chunks. The Hugging Face embedding model converts the chunks into vectors. Chroma stores the vectors, chunk text, and filenames in the session's collection. SQLite records the uploaded filename.
3. **Ask and retrieve.** Streamlit sends the question and conversation history to FastAPI. The backend embeds the question and retrieves the four closest chunks by default from the session's collection.
4. **Generate and display.** LangChain sends the retrieved passages, question, and history to Gemini. FastAPI stores the user message and answer in SQLite. Streamlit displays the answer and the retrieved excerpts.

## Final goal

Deliver a document Q&A workflow people can trust from upload through follow-up. The following checks define when the workflow is ready.

- A user can upload each supported format and get an answer to a question whose evidence is in that document.
- A supported answer includes excerpts and filenames that substantiate it. When the documents lack enough evidence, the chatbot says so.
- A user can reopen a conversation after a browser refresh or backend restart and ask a follow-up that uses the saved history.
- A shared deployment restricts access to each session's files and conversations to its owner. Uploaded files stay within application-managed storage.
- A repeatable E2E check covers upload, retrieval, supported and unsupported questions, session recovery, and access boundaries.

The current app stores session records and messages in SQLite and keeps the vector index in Chroma. It still needs a resume flow in Streamlit, server-side use of saved history, stronger grounding checks, and session ownership enforcement before it meets these criteria.

## Technology stack

| Layer | Current technology | Role |
| --- | --- | --- |
| Runtime and setup | Python 3.10 in the documented setup, `venv`, pip, optional npm wrappers | Runs the application and installs its Python dependencies. |
| User interface | Streamlit, Requests | Uploads documents, sends chat requests, and renders answers and excerpts. |
| API | FastAPI, Uvicorn, Pydantic, `python-multipart` | Serves the API, validates request and response data, and receives multipart uploads. |
| Text extraction | `pypdf`, `python-docx`, Python text I/O | Extracts text from PDF, DOCX, and TXT files. |
| Chunking and orchestration | LangChain, `RecursiveCharacterTextSplitter` | Splits text into overlapping chunks and wires the generation prompt and response parser. |
| Embeddings | Hugging Face `BAAI/bge-small-en-v1.5`, Sentence Transformers, Transformers, PyTorch | Encodes document chunks and questions for semantic search. |
| Vector storage | Persistent Chroma through `langchain-chroma` | Stores and retrieves chunks in a collection per session. |
| Session storage | SQLite through Python's `sqlite3` | Stores session records, uploaded filenames, and chat messages. |
| Answer generation | Google Gemini through `langchain-google-genai` | Generates answers from the passages supplied by the backend. The model is configurable with `LLM_MODEL`. |
| Configuration | `python-dotenv`, environment variables | Loads credentials and application settings. |

Keep these components as the baseline for E2E work. When updating dependencies, verify installation and rerun the E2E acceptance checks on the documented Python version. When changing the embedding model, re-index the existing documents so their vectors are compatible with the new question embeddings.

See the [root README](../README.md) for setup and API usage, the [E2E plan](PLAN.md) for implementation details, and the [dependency manifest](../requirements.txt) for the Python packages.
