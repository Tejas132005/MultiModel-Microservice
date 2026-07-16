import time
from loguru import logger
import chromadb
from sentence_transformers import SentenceTransformer
from fastapi import HTTPException

from retrieval_service.config import Settings
from retrieval_service.schemas.retrieval import RetrievalRequest, RetrievalResponse, RetrievedChunk
from shared_paths import CHROMA_DIR


class RetrievalService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.chroma_path = CHROMA_DIR

        logger.info(f"Initializing ChromaDB at {self.chroma_path}")
        self._init_chroma()

        logger.info(f"Loading Embedding Model: {self.settings.EMBEDDING_MODEL}")
        self.model = SentenceTransformer(self.settings.EMBEDDING_MODEL)

    def _init_chroma(self):
        """Create / refresh the persistent Chroma client (needed after other processes write)."""
        self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)

    def _get_collection(self, name: str):
        try:
            return self.chroma_client.get_collection(name=name)
        except Exception:
            # Client may be stale after another process wrote embeddings
            self._init_chroma()
            try:
                return self.chroma_client.get_collection(name=name)
            except Exception as e:
                logger.error(f"Collection not found: {str(e)}")
                raise HTTPException(
                    status_code=404,
                    detail=f"Collection '{name}' not found. Run Embeddings first.",
                )

    async def retrieve(self, request: RetrievalRequest) -> RetrievalResponse:
        start_time = time.time()

        # Always refresh client so we see embeddings written by the embedding service
        self._init_chroma()
        collection = self._get_collection(request.collection_name)

        total_in_collection = collection.count()
        if total_in_collection == 0:
            logger.warning(f"Collection '{request.collection_name}' is empty")
            return RetrievalResponse(
                query=request.query,
                chunks=[],
                total_retrieved=0,
                retrieval_time_seconds=time.time() - start_time,
            )

        logger.info(f"Encoding query: '{request.query}'")
        query_embedding = self.model.encode([request.query]).tolist()

        where_clause = None
        if request.document_id is not None:
            where_clause = {"document_id": int(request.document_id)}

        n_results = min(max(int(request.top_k), 1), total_in_collection)
        logger.info(
            f"Querying ChromaDB (n_results={n_results}, filter={where_clause}, "
            f"collection_size={total_in_collection})"
        )

        try:
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=n_results,
                where=where_clause,
            )
        except Exception as e:
            # Common when filter matches fewer docs than n_results, or client is stale
            logger.warning(f"Chroma query failed ({e}); retrying with refreshed client")
            self._init_chroma()
            collection = self._get_collection(request.collection_name)
            total_in_collection = collection.count()
            if total_in_collection == 0:
                return RetrievalResponse(
                    query=request.query,
                    chunks=[],
                    total_retrieved=0,
                    retrieval_time_seconds=time.time() - start_time,
                )
            n_results = min(max(int(request.top_k), 1), total_in_collection)
            try:
                results = collection.query(
                    query_embeddings=query_embedding,
                    n_results=n_results,
                    where=where_clause,
                )
            except Exception as retry_err:
                # Last resort: drop filter if it causes empty/invalid queries
                if where_clause is not None:
                    logger.warning(f"Filtered query failed ({retry_err}); querying without filter")
                    results = collection.query(
                        query_embeddings=query_embedding,
                        n_results=n_results,
                    )
                else:
                    logger.error(f"Retrieval query failed: {retry_err}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Retrieval query failed: {retry_err}",
                    )

        chunks = []
        if results and results["ids"] and results["ids"][0]:
            ids = results["ids"][0]
            documents = results["documents"][0]
            metadatas = results["metadatas"][0]
            distances = results["distances"][0]

            for i in range(len(ids)):
                meta = metadatas[i] or {}
                # If a document_id filter was requested, keep only matching chunks
                if request.document_id is not None:
                    meta_doc_id = meta.get("document_id")
                    try:
                        if int(meta_doc_id) != int(request.document_id):
                            continue
                    except (TypeError, ValueError):
                        continue

                chunks.append(
                    RetrievedChunk(
                        chunk_id=ids[i],
                        content=documents[i],
                        score=distances[i],
                        metadata=meta,
                    )
                )

        chunks.sort(key=lambda x: x.score)

        retrieval_time = time.time() - start_time
        logger.info(f"Retrieved {len(chunks)} chunks in {retrieval_time:.4f}s")

        return RetrievalResponse(
            query=request.query,
            chunks=chunks,
            total_retrieved=len(chunks),
            retrieval_time_seconds=retrieval_time,
        )
