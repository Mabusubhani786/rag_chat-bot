# Qivo technology stack

Qivo is a private RAG chatbot. Each verified active user uploads their own documents and asks questions answered from those documents. All product accounts receive the same features and limits. See the [PRD](PRD.md) and [architecture](ARCHITECTURE.md).

| Layer | Technology | Purpose |
| --- | --- | --- |
| Frontend | Vue 3, TypeScript, Vite, Vue Router, Pinia, shadcn-vue and Tailwind CSS. TanStack Vue Query is planned for server state. | Auth uses its own layout. The workspace keeps the sidebar mounted as route content changes. Pinia manages shared client state. Vue Query will cache and refetch authorized API data. |
| API | Python 3.13, FastAPI, Pydantic, HTTPX, Uvicorn and uv | Validate requests, verify identity, enforce ownership, coordinate transactions and serve protected resources. |
| API documentation | FastAPI Swagger UI and OpenAPI 3.1 | Serve Swagger at `/docs` and the schema at `/openapi.json`. Generate the tracked [OpenAPI file](../backend/openapi.json) from implemented routes and check for drift after route changes. |
| Identity | Appwrite Auth and session-bound JWT | Appwrite manages credentials and issues JWTs. FastAPI checks the current session, Qivo account state and resource ownership. TablesDB stores account profile and non-secret session metadata. |
| Database | Appwrite TablesDB | Use the 14 application tables defined in the [v4 schema](IMPLEMENTATION/SCHEMA.md) for account, document, chunk, chat, inbox, quota, job and deletion state. Keep the control table in an independent Appwrite project. |
| Vector index | Appwrite VectorsDB with cosine HNSW, pending staging proof | Store precomputed embeddings and opaque chunk/scope references. Query with the authorized owner and generation filters. TablesDB remains authoritative for passage text, citations, and access. [Appwrite vector search](https://appwrite.io/docs/products/databases/vectorsdb/vector-search) |
| File storage | Cloudinary | Store protected originals and safe previews. Save opaque asset metadata on the exact document version. FastAPI reauthorizes access before serving bytes. |
| Status and inbox | Appwrite Realtime, TablesDB and API polling | TablesDB stores the first explicit read timestamp. Realtime sends an owner-only revision and clients refetch saved state through FastAPI. Polling recovers missed hints. |
| Transactional email | Python `smtplib` and authenticated TLS SMTP | Send the 24-hour signup temporary password using server-side settings. Account recovery is planned. |
| Processing | Isolated Render workers and safety checks | Scan, parse, OCR when supported, derive exact locators, and publish eligible evidence. |
| Embeddings and inference | Two private llama.cpp services. BAAI BGE-small-en-v1.5 encodes chunks and questions. Qwen3 is the answer model candidate. | Use 384-dimensional embeddings and pin the encoder and tokenizer to the indexed revision. Respect the 512-token encoder input limit. Generate bounded claim drafts with evidence IDs. Benchmark quality and latency on approved fixtures before launch. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) |
| Hosting | Vercel frontend, Render FastAPI and workers, Appwrite Cloud, Cloudinary | Separate product runtime and protected processing workloads. |

## Deployment and verification

- Keep Appwrite, Cloudinary, SMTP and model service credentials in protected runtime settings. The backend reads model URLs, aliases and optional API keys from environment variables. [Backend model setup](../backend/README.md#private-model-setup)
- Keep worker/deployment credentials and control-project access separate from product sessions. Readiness, deletion, restore and incident handling are infrastructure concerns.
- Lock the Python dependencies with uv and use reproducible image/model versions. Use current synthetic and authorized evaluation fixtures to verify the target formats, access control, grounding, citation validity, recovery and provider limits.
- The repository includes the TablesDB migration runner, provider checks, private model adapters, and the OpenAPI export for liveness and authentication. The [implementation plan](IMPLEMENTATION/PLAN.md) tracks remaining product APIs, worker integration and live provider checks.
