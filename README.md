# Production RAG Microservice Architecture

This is a production-ready Retrieval-Augmented Generation (RAG) platform using a microservice architecture.

## Architecture

The system consists of 6 independent microservices communicating via HTTP APIs. Each service runs on its own port and is built with FastAPI.

1. **Document Service** (Port `8001`): Handles document upload, storage, and metadata management (SQLite).
2. **Embedding Service** (Port `8002`): Ingests PDFs, extracts text, chunks it, generates embeddings using SentenceTransformers, and stores vectors in ChromaDB.
3. **Retrieval Service** (Port `8003`): Performs semantic similarity search against ChromaDB using the same embedding model.
4. **Rerank Service** (Port `8004`): Reranks retrieved chunks using a CrossEncoder model for higher accuracy.
5. **LLM Service** (Port `8005`): Uses LangChain and Groq API to generate answers based ONLY on the provided context chunks.
6. **Graph Service** (Port `8006`): LangGraph orchestration service that coordinates the entire flow (Retrieve → Rerank → Generate).

## Tech Stack

- **Framework**: FastAPI
- **LLM / Orchestration**: LangChain, LangGraph, Groq API
- **Vector Database**: ChromaDB
- **Relational Database**: SQLite + SQLAlchemy (Async) + aiosqlite
- **ML Models**: SentenceTransformers (Embeddings), CrossEncoder (Reranking)
- **Data Validation**: Pydantic v2
- **Document Processing**: PyPDF2

## Prerequisites

1. Python 3.10+
2. Set your Groq API key in the `.env` file:
   ```env
   GROQ_API_KEY=your_api_key_here
   ```

## Setup & Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. The application configuration is managed via the `.env` file in the root directory.

## Running the Services

Since this is a microservice architecture, each service must be started independently. Open a separate terminal for each service and run the corresponding command:

**Terminal 1 (Document Service):**
```bash
python -m uvicorn document_service.main:app --port 8001 --reload
```

**Terminal 2 (Embedding Service):**
```bash
python -m uvicorn embedding_service.main:app --port 8002 --reload
```

**Terminal 3 (Retrieval Service):**
```bash
python -m uvicorn retrieval_service.main:app --port 8003 --reload
```

**Terminal 4 (Rerank Service):**
```bash
python -m uvicorn rerank_service.main:app --port 8004 --reload
```

**Terminal 5 (LLM Service):**
```bash
python -m uvicorn llm_service.main:app --port 8005 --reload
```

**Terminal 6 (Graph Service):**
```bash
python -m uvicorn graph_service.main:app --port 8006 --reload
```

## API Documentation

Each service provides its own Swagger UI documentation:
- Document: http://localhost:8001/docs
- Embedding: http://localhost:8002/docs
- Retrieval: http://localhost:8003/docs
- Rerank: http://localhost:8004/docs
- LLM: http://localhost:8005/docs
- Graph: http://localhost:8006/docs

## Expected Flow

1. Upload a PDF using the **Document Service** (`POST /documents/upload`).
2. Trigger the embedding pipeline via the **Embedding Service** (`POST /embedding/embed` with the `document_id` and `file_path`).
3. Ask a question via the **Graph Service** (`POST /graph/chat`). The graph will automatically orchestrate retrieval, reranking, and generation.
