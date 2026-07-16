import time
from loguru import logger
from fastapi import HTTPException
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from llm_service.config import Settings
from llm_service.schemas.llm import (
    GenerateRequest, GenerateResponse, ModelListResponse, ModelInfo,
    LoadModelResponse, UnloadModelResponse
)

# Groq model IDs that are currently supported
GROQ_MODELS = {
    "llama-3.3-70b-versatile": "key1",
    "llama-3.1-8b-instant": "key2",
}

# Legacy aliases mapped to current Groq IDs
MODEL_ALIASES = {
    "llama-3.1-70b-versatile": "llama-3.3-70b-versatile",
}


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.active_model = self.settings.DEFAULT_MODEL
        self.available_models = [
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "llama3.2",
            "qwen:1.8b",
        ]

    def _resolve_model(self, model_name: str) -> str:
        return MODEL_ALIASES.get(model_name, model_name)

    def _build_prompt(self) -> ChatPromptTemplate:
        system_template = """You are a strict document question-answering assistant. 
You MUST answer ONLY using the provided document context. 
Never use outside knowledge. 
Never assume or infer information not stated in the context. 
Never fabricate facts. 
If the answer is not present in the context, reply EXACTLY: "This question is not related to the uploaded document." 
Do not hallucinate. 
Always cite retrieved chunk numbers if available.

Context:
{context}"""

        human_template = "Question: {question}"

        return ChatPromptTemplate.from_messages([
            ("system", system_template),
            ("human", human_template)
        ])

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        start_time = time.time()

        model_name = self._resolve_model(request.model_name or self.active_model)
        logger.info(f"Generating answer using model: {model_name}")

        if not request.context_chunks:
            return GenerateResponse(
                query=request.query,
                answer=(
                    "No relevant document context was found. "
                    "Upload a text-based PDF and click Embeddings before asking questions."
                ),
                model_used=model_name,
                generation_time_seconds=time.time() - start_time,
                context_chunks_used=0,
            )

        try:
            if model_name in ["llama3.2", "qwen:1.8b"]:
                try:
                    from langchain_community.chat_models import ChatOllama
                except ImportError as e:
                    raise HTTPException(
                        status_code=500,
                        detail=f"Ollama support not available: {e}",
                    )
                llm = ChatOllama(model=model_name, temperature=0.1)
            elif model_name in GROQ_MODELS:
                api_key = ( 
                    self.settings.GROQ_API_KEY_1
                    if GROQ_MODELS[model_name] == "key1"
                    else self.settings.GROQ_API_KEY_2
                )
                if not api_key:
                    raise HTTPException(
                        status_code=500,
                        detail="Groq API key is not configured in .env",
                    )
                llm = ChatGroq(
                    api_key=api_key.strip('"'),
                    model_name=model_name,
                    temperature=0.1,
                )
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported model '{model_name}'. Available: {self.available_models}",
                )

            context_parts = [
                f"[Chunk {chunk.chunk_id}]: {chunk.content}"
                for chunk in request.context_chunks
            ]
            context_str = "\n\n".join(context_parts)

            prompt = self._build_prompt()
            chain = prompt | llm

            logger.info(f"Invoking LLM with query: '{request.query}'")
            response = await chain.ainvoke({
                "context": context_str,
                "question": request.query
            })

            answer = response.content

            if "not related to the uploaded document" in answer.lower():
                answer = "This question is not related to the uploaded document."

            gen_time = time.time() - start_time
            logger.info(f"Generation complete in {gen_time:.4f}s")

            return GenerateResponse(
                query=request.query,
                answer=answer,
                model_used=model_name,
                generation_time_seconds=gen_time,
                context_chunks_used=len(request.context_chunks)
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise HTTPException(status_code=500, detail=f"LLM generation failed: {e}")

    async def list_models(self) -> ModelListResponse:
        models = [
            ModelInfo(
                name=m,
                provider="Groq" if m in GROQ_MODELS else "Ollama",
                status="active" if m == self.active_model else "available"
            ) for m in self.available_models
        ]
        return ModelListResponse(models=models)

    async def load_model(self, model_name: str) -> LoadModelResponse:
        resolved = self._resolve_model(model_name)
        if resolved in self.available_models:
            self.active_model = resolved
            return LoadModelResponse(message="Model loaded", model_name=resolved)
        return LoadModelResponse(message="Model not available", model_name=model_name)

    async def unload_model(self) -> UnloadModelResponse:
        self.active_model = self.settings.DEFAULT_MODEL
        return UnloadModelResponse(message="Model unloaded to default")
