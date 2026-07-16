# Working Guide — AntiGravity RAG Platform

This document explains how the project works end-to-end: tech stack, architecture, service connections, how to run it, and how each button/API fits together.

**Diagrams**

| Topic | Image |
|--------|--------|
| How the server works | [Section 5](#5-architecture-how-the-server-works) · [`static/images/server-architecture.svg`](static/images/server-architecture.svg) |
| Run AI pipeline | [Section 6](#6-run-ai-pipeline) · [`static/images/run-ai-pipeline.svg`](static/images/run-ai-pipeline.svg) |

---

## 1. What this project does

This is a **RAG (Retrieval-Augmented Generation)** application:

1. User uploads a **PDF**
2. The system **extracts text**, **chunks** it, and **embeds** chunks into a vector database
3. User asks a question
4. The system **retrieves** relevant chunks, **reranks** them, then asks an **LLM** to answer **only from that context**

It is built as **6 FastAPI microservices** plus a static **frontend**.

---

## 2. Tech stack

| Layer | Technology | Role |
|--------|------------|------|
| Frontend | HTML, Bootstrap 5, vanilla JS | Upload PDF, pick model, run pipeline |
| API framework | FastAPI + Uvicorn | Each microservice HTTP API |
| Orchestration | LangGraph | Chains Embed → Retrieve → Rerank → Generate |
| LLM | LangChain + Groq API | Answer generation from context |
| Optional local LLM | Ollama (`llama3.2`, `qwen:1.8b`) | Local models via LangChain |
| Embeddings | SentenceTransformers `all-MiniLM-L6-v2` | Convert text → vectors |
| Reranking | CrossEncoder `ms-marco-MiniLM-L-6-v2` | Reorder retrieved chunks by relevance |
| Vector DB | ChromaDB (`./chroma_db`) | Store / search chunk embeddings |
| Metadata DB | SQLite + SQLAlchemy async + aiosqlite (`documents.db`) | Document records |
| File storage | `./uploads/` | Saved PDF files |
| PDF parsing | PyPDF2 (+ PyMuPDF fallback) | Extract text from PDFs |
| Chunking | LangChain `RecursiveCharacterTextSplitter` | Split pages into overlapping chunks |
| Config | `.env` + pydantic-settings | Ports, URLs, API keys, model settings |
| Validation | Pydantic v2 | Request/response schemas |
| Inter-service HTTP | httpx (backend), `fetch` (frontend) | Service-to-service calls |
| Logging | loguru | Service logs |

Python **3.10+** recommended. Dependencies are in `requirements.txt`.

---

## 3. Folder structure (what matters)

```
multimodal_prototype/
├── frontend/                 # UI (open index.html)
│   ├── index.html
│   ├── js/                   # upload.js, pipeline.js, api.js, models.js, ...
│   └── css/
├── document_service/         # Port 8001 — upload + metadata
├── embedding_service/        # Port 8002 — PDF → chunks → ChromaDB
├── retrieval_service/        # Port 8003 — semantic search
├── rerank_service/           # Port 8004 — CrossEncoder rerank
├── llm_service/              # Port 8005 — Groq / Ollama answers
├── graph_service/            # Port 8006 — LangGraph orchestrator
├── shared_paths.py           # Absolute paths for DB / uploads / chroma
├── run_all_services.py       # Starts all 6 services
├── static/images/            # Architecture diagrams used in working.md
│   ├── server-architecture.svg
│   └── run-ai-pipeline.svg
├── .env                      # Keys, ports, URLs
├── requirements.txt
├── working.md                # This guide
├── documents.db              # SQLite metadata (created at runtime)
├── uploads/                  # Uploaded PDFs
├── chroma_db/                # Vector store
│
├── upload_document/          # LEGACY — not used by current app
└── embeddings/               # LEGACY — not used by current app
```

**Not required to run the app:** `upload_document/`, `embeddings/`.  
Current upload path is `document_service` + `frontend`.

---

## 4. Services and ports

| Service | Port | Base URL | Main job |
|---------|------|----------|----------|
| Document | 8001 | `http://localhost:8001` | Upload PDF, list/get/delete docs |
| Embedding | 8002 | `http://localhost:8002` | Extract, chunk, embed, store in Chroma |
| Retrieval | 8003 | `http://localhost:8003` | Semantic search over Chroma |
| Rerank | 8004 | `http://localhost:8004` | Rerank retrieved chunks |
| LLM | 8005 | `http://localhost:8005` | Generate grounded answer |
| Graph | 8006 | `http://localhost:8006` | Full pipeline orchestration |

Swagger docs for each service: `http://localhost:800X/docs`

---

## 5. Architecture (how the server works)

Static diagram: [`static/images/server-architecture.svg`](static/images/server-architecture.svg)

![How the server works — microservice architecture](static/images/server-architecture.svg)

### What this diagram shows

| Piece | Role |
|--------|------|
| **Frontend** | Upload PDF, ask questions, click Run AI |
| **Document :8001** | Saves PDF to `uploads/` and metadata to `documents.db` |
| **Graph :8006** | Orchestrator — calls the other services in order |
| **Embedding :8002** | PDF → text → chunks → vectors into `chroma_db/` |
| **Retrieval :8003** | Semantic search over `chroma_db/` |
| **Rerank :8004** | CrossEncoder reorders chunks |
| **LLM :8005** | Grounded answer via Groq |
| **Groq Cloud** | Hosted LLM API |

### Shared data

- **SQLite (`documents.db`)** — document id, original filename, absolute `file_path`, size, pages, status
- **Disk (`uploads/`)** — actual PDF bytes
- **ChromaDB (`chroma_db/`)** — chunk text + embeddings + metadata (`document_id`, `page_number`, `section`, …)

Embedding and Retrieval both use the same Chroma path (via `shared_paths.py`). Retrieval refreshes its Chroma client so it sees new embeddings written by the Embedding service.

---

## 6. Run AI pipeline

Static diagram: [`static/images/run-ai-pipeline.svg`](static/images/run-ai-pipeline.svg)

![Run AI pipeline — Embed → Retrieve → Rerank → Generate](static/images/run-ai-pipeline.svg)

When you click **Run AI**, the Graph service runs this flow automatically:

| Step | Node | Call | Result |
|------|------|------|--------|
| 0 | — | Frontend → `POST /graph/chat` | Starts orchestration |
| 1 | **Embed** | Graph → Embedding `:8002` | Chunks + vectors stored in Chroma |
| 2 | **Retrieve** | Graph → Retrieval `:8003` | Top similar chunks (`top_k × 2`) |
| 3 | **Rerank** | Graph → Rerank `:8004` | Best chunks (`top_k`) |
| 4 | **Generate** | Graph → LLM `:8005` → Groq | Final answer from context only |
| 5 | — | Graph → Frontend | `answer` + `sources` + timings |

You do **not** need to click Embeddings first for Run AI — Graph embeds automatically.

### Diagram index

| Diagram | File | Used in |
|---------|------|---------|
| How the server works | [`static/images/server-architecture.svg`](static/images/server-architecture.svg) | Section 5 |
| Run AI pipeline | [`static/images/run-ai-pipeline.svg`](static/images/run-ai-pipeline.svg) | Section 6 |

---

## 7. Frontend button behavior

| Button | What it does |
|--------|----------------|
| **Upload** | `POST /documents/upload` → stores PDF + sets `AppState.documentId` / `filePath` |
| **Embeddings** | `POST /embedding/embed` only (manual) |
| **Re-rank** | Auto-embed (if needed) → retrieve → rerank → show ranked chunks |
| **Relevant Answer** | Auto-embed → retrieve → rerank → show context (**no LLM**) |
| **Run AI** | `POST /graph/chat` → **Embed → Retrieve → Rerank → Generate** |

Frontend API base URLs live in `frontend/js/api.js`.

---

## 8. Important API endpoints

### Document Service `:8001`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/documents/upload` | Upload PDF (`multipart/form-data`, field `file`) |
| GET | `/documents` | List documents |
| GET | `/documents/{id}` | Get one document |
| DELETE | `/documents/{id}` | Delete document + file |

### Embedding Service `:8002`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/embedding/embed` | Embed a document `{document_id, file_path}` |
| POST | `/embedding/rebuild` | Rebuild embeddings |
| GET | `/embedding/status` | Model / Chroma status |
| GET | `/embedding/collections` | List collections |
| DELETE | `/embedding/collection?collection_name=documents` | Delete collection |

### Retrieval Service `:8003`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/retrieval/retrieve` | `{query, top_k, document_id?, collection_name}` |

### Rerank Service `:8004`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/rerank` | `{query, chunks, top_k}` |

### LLM Service `:8005`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/llm/generate` | `{query, context_chunks, model_name?}` |
| GET | `/llm/models` | List models |
| POST | `/llm/load` | Switch active model |
| POST | `/llm/unload` | Reset to default |

### Graph Service `:8006`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/graph/chat` | Full RAG: `{query, document_id, file_path?, top_k?, model_name?}` |

---

## 9. How to run the project

### Prerequisites

1. Python 3.10+
2. Install deps:

```bash
pip install -r requirements.txt
```

3. Configure `.env` (project root):

```env
GROQ_API_KEY_1=your_groq_key_1
GROQ_API_KEY_2=your_groq_key_2
EMBEDDING_MODEL=all-MiniLM-L6-v2
DOCUMENT_SERVICE_URL=http://localhost:8001
EMBEDDING_SERVICE_URL=http://localhost:8002
RETRIEVAL_SERVICE_URL=http://localhost:8003
RERANK_SERVICE_URL=http://localhost:8004
LLM_SERVICE_URL=http://localhost:8005
```

### Start all services

From project root:

```bash
python run_all_services.py
```

This script:

- Frees ports 8001–8006 if leftover processes are holding them
- Starts all 6 microservices
- Prints status for each service

Stop with `Ctrl+C`.

### Open the UI

Open in a browser:

```text
frontend/index.html
```

(Hard refresh with `Ctrl+F5` after JS changes.)

### Typical user flow

1. Start services with `python run_all_services.py`
2. Open `frontend/index.html`
3. Select a Groq model (default: `llama-3.3-70b-versatile`)
4. Upload a **text-based PDF** (not a scanned image-only PDF)
5. Enter a question
6. Click **Run AI**

---

## 10. Models

### Groq (cloud)

| Model ID | Notes |
|----------|--------|
| `llama-3.3-70b-versatile` | Default / Key 1. Replaces deprecated `llama-3.1-70b-versatile` |
| `llama-3.1-8b-instant` | Faster / Key 2 |

Legacy alias: requests for `llama-3.1-70b-versatile` are mapped to `llama-3.3-70b-versatile` in `llm_service`.

### Ollama (local, optional)

| Model | Notes |
|-------|--------|
| `llama3.2` | Requires Ollama running locally |
| `qwen:1.8b` | Requires Ollama running locally |

---

## 11. Chunking & retrieval defaults

From `.env` / service settings:

| Setting | Default | Meaning |
|---------|---------|---------|
| `CHUNK_SIZE` | 900 | Characters per chunk |
| `CHUNK_OVERLAP` | 150 | Overlap between chunks |
| `TOP_K` | 5 | Final chunks after rerank |
| Graph retrieve | `top_k * 2` | Fetches more candidates before rerank |

Chunk metadata stored in Chroma:

- `document_id`
- `chunk_id`
- `source` (file path)
- `page_number`
- `section`

---

## 12. LLM grounding rules

The LLM is prompted to:

- Answer **only** from provided document context
- Not invent facts
- Reply exactly: `"This question is not related to the uploaded document."` when context does not contain the answer

So if retrieval finds chunks but the topic is missing from the PDF, you may still get “not related” — that is expected RAG behavior, not a broken pipeline.

---

## 13. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `WinError 10048` / port in use | Old Python processes still on 8001–8006 | Run `python run_all_services.py` again (it frees ports), or kill those PIDs |
| “No relevant document context…” | Old UI / no embed / empty Chroma | Hard refresh UI; use **Run AI** (auto-embeds); confirm Embeddings creates chunks > 0 |
| “No extractable text” | Scanned / image-only PDF | Use a text-based PDF or OCR first |
| “Retrieval service failed” | Stale Chroma client / empty collection | Fixed in current retrieval code; restart services after pull |
| LLM 500 on 70B model | Deprecated model id | Use `llama-3.3-70b-versatile` |
| Ollama models fail | Ollama not installed/running | Install Ollama and pull the model, or use Groq |
| Document list 500 | Old schema without `from_attributes` | Fixed in current `document_service` schemas |

### Quick health checks

```text
http://localhost:8001/docs
http://localhost:8002/docs
http://localhost:8003/docs
http://localhost:8004/docs
http://localhost:8005/docs
http://localhost:8006/docs
```

```text
GET  http://localhost:8001/documents
GET  http://localhost:8002/embedding/status
GET  http://localhost:8005/llm/models
```

---

## 14. Design notes (current behavior)

1. **Graph owns the full path** for Run AI: Embed → Retrieve → Rerank → Generate.
2. **Frontend** also auto-embeds before Relevant Answer / Re-rank if the current document is not embedded yet.
3. **Absolute paths** (`shared_paths.py`) keep SQLite, uploads, and Chroma consistent regardless of working directory.
4. **Embedding** deletes old chunks for the same `document_id` before re-adding (avoids duplicates).
5. **Legacy folders** `upload_document/` and `embeddings/` are leftover prototypes and are **not** started by `run_all_services.py`.

---

## 15. One-line mental model

**Upload PDF → Graph embeds it into Chroma → retrieves similar chunks → reranks → Groq answers from those chunks only.**
