# API Endpoints Reference

All microservice endpoints for the RAG platform.

---

## 1. Document Service — `http://localhost:8001`

| Method | Endpoint | Description | Request | Response |
|--------|----------|-------------|---------|----------|
| `POST` | `/documents/upload` | Upload a PDF document | `multipart/form-data` — field: `file` | `DocumentUploadResponse` |
| `GET` | `/documents` | List all uploaded documents | — | `DocumentListResponse` |
| `GET` | `/documents/{document_id}` | Get a single document by ID | Path param: `document_id` (int) | `DocumentResponse` |
| `DELETE` | `/documents/{document_id}` | Delete a document | Path param: `document_id` (int) | `204 No Content` |

### Schemas

**DocumentUploadResponse**
```json
{
  "message": "Document uploaded successfully",
  "document_id": 1,
  "filename": "policy.pdf",
  "file_path": "/absolute/path/to/file.pdf",
  "file_size": 204800,
  "upload_timestamp": "2026-07-16T10:00:00"
}
```

**DocumentResponse**
```json
{
  "id": 1,
  "filename": "uuid.pdf",
  "original_filename": "policy.pdf",
  "file_path": "/absolute/path/to/file.pdf",
  "file_size": 204800,
  "content_type": "application/pdf",
  "page_count": 12,
  "upload_timestamp": "2026-07-16T10:00:00",
  "status": "uploaded"
}
```

---

## 2. Embedding Service — `http://localhost:8002`

| Method | Endpoint | Description | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `POST` | `/embedding/embed` | Extract, chunk, embed, and store a document | `EmbedRequest` | `EmbedResponse` |
| `POST` | `/embedding/rebuild` | Delete old embeddings and re-embed | `RebuildRequest` | `RebuildResponse` |
| `DELETE` | `/embedding/collection?collection_name=documents` | Delete a ChromaDB collection | Query param: `collection_name` | `DeleteCollectionResponse` |
| `GET` | `/embedding/collections` | List all ChromaDB collections | — | `CollectionListResponse` |
| `GET` | `/embedding/status` | Get embedding service status | — | `EmbeddingStatusResponse` |

### Schemas

**EmbedRequest**
```json
{
  "document_id": 1,
  "file_path": "/absolute/path/to/file.pdf"
}
```

**EmbedResponse**
```json
{
  "message": "Document successfully embedded",
  "document_id": 1,
  "total_chunks": 42,
  "collection_name": "documents",
  "processing_time_seconds": 3.21
}
```

---

## 3. Retrieval Service — `http://localhost:8003`

| Method | Endpoint | Description | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `POST` | `/retrieval/retrieve` | Semantic search on ChromaDB | `RetrievalRequest` | `RetrievalResponse` |

### Schemas

**RetrievalRequest**
```json
{
  "query": "What is the leave policy?",
  "top_k": 5,
  "document_id": 1,
  "collection_name": "documents"
}
```

**RetrievalResponse**
```json
{
  "query": "What is the leave policy?",
  "chunks": [
    {
      "chunk_id": "1_chunk_0",
      "content": "Employees are entitled to...",
      "score": 0.342,
      "metadata": {
        "document_id": 1,
        "page_number": 3,
        "section": "Leave Policy"
      }
    }
  ],
  "total_retrieved": 5,
  "retrieval_time_seconds": 0.08
}
```

---

## 4. Rerank Service — `http://localhost:8004`

| Method | Endpoint | Description | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `POST` | `/rerank` | Rerank retrieved chunks using CrossEncoder | `RerankRequest` | `RerankResponse` |

### Schemas

**RerankRequest**
```json
{
  "query": "What is the leave policy?",
  "chunks": [
    {
      "chunk_id": "1_chunk_0",
      "content": "Employees are entitled to...",
      "score": 0.342,
      "metadata": {}
    }
  ],
  "top_k": 5
}
```

**RerankResponse**
```json
{
  "query": "What is the leave policy?",
  "ranked_chunks": [
    {
      "chunk_id": "1_chunk_3",
      "content": "Annual leave is 24 days...",
      "original_score": 0.55,
      "rerank_score": 9.82,
      "metadata": {}
    }
  ],
  "rerank_time_seconds": 0.15
}
```

---

## 5. LLM Service — `http://localhost:8005`

| Method | Endpoint | Description | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `POST` | `/llm/generate` | Generate an answer from context chunks | `GenerateRequest` | `GenerateResponse` |
| `GET` | `/llm/models` | List available LLM models | — | `ModelListResponse` |
| `POST` | `/llm/load` | Load / switch active model | `LoadModelRequest` | `LoadModelResponse` |
| `POST` | `/llm/unload` | Reset to default model | — | `UnloadModelResponse` |

### Schemas

**GenerateRequest**
```json
{
  "query": "What is the leave policy?",
  "context_chunks": [
    {
      "chunk_id": "1_chunk_3",
      "content": "Annual leave is 24 days...",
      "metadata": {}
    }
  ],
  "model_name": "llama-3.1-70b-versatile"
}
```

**GenerateResponse**
```json
{
  "query": "What is the leave policy?",
  "answer": "According to the document, employees are entitled to 24 days of annual leave...",
  "model_used": "llama-3.1-70b-versatile",
  "generation_time_seconds": 2.14,
  "context_chunks_used": 3
}
```

---

## 6. Graph Service — `http://localhost:8006`

| Method | Endpoint | Description | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `POST` | `/graph/chat` | Run the full RAG pipeline (Retrieve → Rerank → Generate) | `ChatRequest` | `ChatResponse` |

### Schemas

**ChatRequest**
```json
{
  "query": "What is the leave policy?",
  "document_id": 1,
  "top_k": 5,
  "model_name": "llama-3.1-70b-versatile"
}
```

**ChatResponse**
```json
{
  "query": "What is the leave policy?",
  "answer": "According to the document...",
  "sources": [
    {
      "chunk_id": "1_chunk_3",
      "score": 9.82,
      "page": 3,
      "section": "Leave Policy"
    }
  ],
  "retrieval_time": 0.08,
  "rerank_time": 0.15,
  "generation_time": 2.14,
  "total_time": 2.42
}
```

---

## Swagger UI (Auto-generated docs)

Each service exposes interactive docs at `/docs`:

| Service | Swagger UI |
|---------|------------|
| Document | http://localhost:8001/docs |
| Embedding | http://localhost:8002/docs |
| Retrieval | http://localhost:8003/docs |
| Rerank | http://localhost:8004/docs |
| LLM | http://localhost:8005/docs |
| Graph | http://localhost:8006/docs |
