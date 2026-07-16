import time
from typing import TypedDict, List, Dict, Optional
import httpx
from loguru import logger
from fastapi import HTTPException
from langgraph.graph import StateGraph, START, END

from graph_service.config import Settings
from graph_service.schemas.chat import ChatRequest, ChatResponse


class GraphState(TypedDict):
    query: str
    document_id: Optional[int]
    file_path: Optional[str]
    top_k: int
    model_name: Optional[str]
    embed_time: float
    total_chunks: int
    retrieved_documents: List[Dict]
    reranked_documents: List[Dict]
    answer: str
    sources: List[Dict]
    retrieval_time: float
    rerank_time: float
    generation_time: float


class GraphService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(GraphState)

        workflow.add_node("embed", self.embed_node)
        workflow.add_node("retrieve", self.retrieve_node)
        workflow.add_node("rerank", self.rerank_node)
        workflow.add_node("generate", self.generate_node)

        workflow.add_edge(START, "embed")
        workflow.add_edge("embed", "retrieve")
        workflow.add_edge("retrieve", "rerank")
        workflow.add_edge("rerank", "generate")
        workflow.add_edge("generate", END)

        return workflow.compile()

    def _http_error_detail(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            detail = data.get("detail", response.text)
            return detail if isinstance(detail, str) else str(detail)
        except Exception:
            return response.text or f"HTTP {response.status_code}"

    async def _resolve_file_path(
        self, client: httpx.AsyncClient, document_id: Optional[int], file_path: Optional[str]
    ) -> Optional[str]:
        if file_path:
            return file_path
        if document_id is None:
            return None
        response = await client.get(
            f"{self.settings.DOCUMENT_SERVICE_URL}/documents/{document_id}",
            timeout=30.0,
        )
        if response.status_code >= 400:
            detail = self._http_error_detail(response)
            raise HTTPException(
                status_code=500,
                detail=f"Could not resolve document path: {detail}",
            )
        return response.json().get("file_path")

    async def embed_node(self, state: GraphState) -> GraphState:
        logger.info("Graph Node: Embed")
        start = time.time()
        document_id = state.get("document_id")

        if document_id is None:
            logger.warning("No document_id provided — skipping embed step")
            return {"embed_time": 0.0, "total_chunks": 0, "file_path": state.get("file_path")}

        async with httpx.AsyncClient() as client:
            try:
                file_path = await self._resolve_file_path(
                    client, document_id, state.get("file_path")
                )
                if not file_path:
                    raise HTTPException(
                        status_code=400,
                        detail="Document file path is missing. Re-upload the PDF.",
                    )

                response = await client.post(
                    f"{self.settings.EMBEDDING_SERVICE_URL}/embedding/embed",
                    json={"document_id": document_id, "file_path": file_path},
                    timeout=180.0,
                )
                if response.status_code >= 400:
                    detail = self._http_error_detail(response)
                    logger.error(f"Embedding failed: {detail}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Embedding service failed: {detail}",
                    )

                data = response.json()
                total_chunks = int(data.get("total_chunks") or 0)
                if total_chunks <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            data.get("message")
                            or "No extractable text found. Upload a text-based PDF."
                        ),
                    )

                logger.info(f"Embedded document {document_id}: {total_chunks} chunks")
                return {
                    "file_path": file_path,
                    "embed_time": data.get("processing_time_seconds", time.time() - start),
                    "total_chunks": total_chunks,
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Embedding failed: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Embedding service failed: {e}",
                )

    async def retrieve_node(self, state: GraphState) -> GraphState:
        logger.info("Graph Node: Retrieve")
        start = time.time()

        payload = {
            "query": state["query"],
            "top_k": max(state["top_k"] * 2, state["top_k"]),
            "document_id": state["document_id"],
            "collection_name": "documents",
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.settings.RETRIEVAL_SERVICE_URL}/retrieval/retrieve",
                    json=payload,
                    timeout=60.0,
                )
                if response.status_code >= 400:
                    detail = self._http_error_detail(response)
                    logger.error(f"Retrieval failed: {detail}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Retrieval service failed: {detail}",
                    )
                data = response.json()

                return {
                    "retrieved_documents": data.get("chunks", []),
                    "retrieval_time": data.get("retrieval_time_seconds", time.time() - start),
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Retrieval failed: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Retrieval service failed: {e}",
                )

    async def rerank_node(self, state: GraphState) -> GraphState:
        logger.info("Graph Node: Rerank")
        start = time.time()

        retrieved = state.get("retrieved_documents") or []
        if not retrieved:
            return {
                "reranked_documents": [],
                "rerank_time": 0.0,
            }

        payload = {
            "query": state["query"],
            "chunks": retrieved,
            "top_k": state["top_k"],
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.settings.RERANK_SERVICE_URL}/rerank",
                    json=payload,
                    timeout=60.0,
                )
                if response.status_code >= 400:
                    detail = self._http_error_detail(response)
                    logger.error(f"Rerank failed: {detail}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Rerank service failed: {detail}",
                    )
                data = response.json()

                return {
                    "reranked_documents": data.get("ranked_chunks", []),
                    "rerank_time": data.get("rerank_time_seconds", time.time() - start),
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Rerank failed: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Rerank service failed: {e}",
                )

    async def generate_node(self, state: GraphState) -> GraphState:
        logger.info("Graph Node: Generate")
        start = time.time()

        reranked = state.get("reranked_documents") or []

        context_chunks = [
            {
                "chunk_id": doc["chunk_id"],
                "content": doc["content"],
                "metadata": doc.get("metadata") or {},
            }
            for doc in reranked
        ]

        sources = [
            {
                "chunk_id": doc["chunk_id"],
                "score": doc.get("rerank_score", doc.get("score", 0)),
                "page": (doc.get("metadata") or {}).get("page_number"),
                "section": (doc.get("metadata") or {}).get("section"),
            }
            for doc in reranked
        ]

        payload = {
            "query": state["query"],
            "context_chunks": context_chunks,
            "model_name": state["model_name"],
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.settings.LLM_SERVICE_URL}/llm/generate",
                    json=payload,
                    timeout=90.0,
                )
                if response.status_code >= 400:
                    detail = self._http_error_detail(response)
                    logger.error(f"Generation failed: {detail}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"LLM service failed: {detail}",
                    )
                data = response.json()

                return {
                    "answer": data.get("answer", ""),
                    "sources": sources,
                    "generation_time": data.get("generation_time_seconds", time.time() - start),
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Generation failed: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"LLM service failed: {e}",
                )

    async def chat(self, request: ChatRequest) -> ChatResponse:
        start_total = time.time()

        initial_state = {
            "query": request.query,
            "document_id": request.document_id,
            "file_path": request.file_path,
            "top_k": request.top_k or self.settings.TOP_K,
            "model_name": request.model_name,
            "embed_time": 0.0,
            "total_chunks": 0,
            "retrieved_documents": [],
            "reranked_documents": [],
            "answer": "",
            "sources": [],
            "retrieval_time": 0.0,
            "rerank_time": 0.0,
            "generation_time": 0.0,
        }

        try:
            logger.info(f"Starting Graph Execution for query: '{request.query}'")
            final_state = await self.graph.ainvoke(initial_state)

            total_time = time.time() - start_total
            logger.info(f"Graph Execution complete in {total_time:.2f}s")

            return ChatResponse(
                query=final_state["query"],
                answer=final_state["answer"],
                sources=final_state.get("sources", []),
                retrieval_time=final_state.get("retrieval_time", 0.0),
                rerank_time=final_state.get("rerank_time", 0.0),
                generation_time=final_state.get("generation_time", 0.0),
                total_time=total_time,
                embed_time=final_state.get("embed_time", 0.0),
                total_chunks=final_state.get("total_chunks", 0),
            )
        except HTTPException:
            raise
        except Exception as e:
            detail = str(e)
            known = (
                "Embedding service failed",
                "Retrieval service failed",
                "Rerank service failed",
                "LLM service failed",
                "No extractable text",
            )
            if any(k in detail for k in known):
                raise HTTPException(status_code=500, detail=detail)
            logger.error(f"Graph execution failed: {detail}")
            raise HTTPException(
                status_code=500,
                detail=f"Orchestration graph execution failed: {detail}",
            )
