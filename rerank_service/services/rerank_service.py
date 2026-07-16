import time
from loguru import logger
from sentence_transformers import CrossEncoder

from rerank_service.config import Settings
from rerank_service.schemas.rerank import RerankRequest, RerankResponse, RankedChunk

class RerankService:
    def __init__(self, settings: Settings):
        self.settings = settings
        logger.info(f"Loading CrossEncoder Model: {self.settings.RERANK_MODEL}")
        self.model = CrossEncoder(self.settings.RERANK_MODEL)

    async def rerank(self, request: RerankRequest) -> RerankResponse:
        start_time = time.time()
        
        if not request.chunks:
            return RerankResponse(
                query=request.query,
                ranked_chunks=[],
                rerank_time_seconds=time.time() - start_time
            )
            
        logger.info(f"Reranking {len(request.chunks)} chunks for query: '{request.query}'")
        pairs = [[request.query, chunk.content] for chunk in request.chunks]
        
        scores = self.model.predict(pairs)
        
        ranked_chunks = []
        for chunk, score in zip(request.chunks, scores):
            ranked_chunks.append(RankedChunk(
                chunk_id=chunk.chunk_id,
                content=chunk.content,
                original_score=chunk.score,
                rerank_score=float(score),
                metadata=chunk.metadata
            ))
            
        # Sort by rerank_score descending (higher score = more relevant)
        ranked_chunks.sort(key=lambda x: x.rerank_score, reverse=True)
        
        top_k_chunks = ranked_chunks[:request.top_k]
        
        rerank_time = time.time() - start_time
        logger.info(f"Reranking complete in {rerank_time:.4f}s")
        
        return RerankResponse(
            query=request.query,
            ranked_chunks=top_k_chunks,
            rerank_time_seconds=rerank_time
        )
