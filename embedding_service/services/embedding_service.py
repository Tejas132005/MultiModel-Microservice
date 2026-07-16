import os
import time
import re
from loguru import logger
from typing import List
import chromadb
from sentence_transformers import SentenceTransformer
import PyPDF2
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from embedding_service.config import Settings
from embedding_service.schemas.embedding import (
    EmbedResponse, RebuildResponse, CollectionListResponse,
    CollectionInfo, EmbeddingStatusResponse, DeleteCollectionResponse
)
from shared_paths import CHROMA_DIR


class EmbeddingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.chroma_path = CHROMA_DIR

        logger.info(f"Initializing ChromaDB at {self.chroma_path}")
        self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
        self.collection = self.chroma_client.get_or_create_collection(name="documents")

        logger.info(f"Loading Embedding Model: {self.settings.EMBEDDING_MODEL}")
        self.model = SentenceTransformer(self.settings.EMBEDDING_MODEL)

    def _clean_text(self, raw: str) -> str:
        text = re.sub(r"\n{3,}", "\n\n", raw)
        text = "\n".join(line.rstrip() for line in text.splitlines())
        return text.strip()

    def _detect_section(self, lines: List[str]) -> str:
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if len(stripped) <= 80 and not stripped.endswith((".", ",", ";", ":")):
                if stripped[0].isupper() or re.match(r"^\d+[\.\)]", stripped):
                    return stripped
        return "General"

    def _extract_with_pypdf2(self, file_path: str) -> List[Document]:
        pages: List[Document] = []
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page_num, page in enumerate(reader.pages):
                raw_text = page.extract_text() or ""
                if not raw_text.strip():
                    continue

                cleaned = self._clean_text(raw_text)
                if not cleaned:
                    continue
                lines = cleaned.splitlines()
                section = self._detect_section(lines)

                pages.append(Document(
                    page_content=cleaned,
                    metadata={
                        "source": file_path,
                        "page": page_num + 1,
                        "section": section,
                    }
                ))
        return pages

    def _extract_with_pymupdf(self, file_path: str) -> List[Document]:
        try:
            import fitz
        except ImportError:
            return []

        pages: List[Document] = []
        doc = fitz.open(file_path)
        try:
            for page_num in range(doc.page_count):
                raw_text = doc[page_num].get_text() or ""
                if not raw_text.strip():
                    continue
                cleaned = self._clean_text(raw_text)
                if not cleaned:
                    continue
                lines = cleaned.splitlines()
                section = self._detect_section(lines)
                pages.append(Document(
                    page_content=cleaned,
                    metadata={
                        "source": file_path,
                        "page": page_num + 1,
                        "section": section,
                    }
                ))
        finally:
            doc.close()
        return pages

    def _extract_text_from_pdf(self, file_path: str) -> List[Document]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF not found: {file_path}")

        pages = self._extract_with_pypdf2(file_path)
        if pages:
            return pages

        logger.warning("PyPDF2 extracted no text; trying PyMuPDF fallback")
        return self._extract_with_pymupdf(file_path)

    def _chunk_text(self, pages: List[Document], chunk_size: int, chunk_overlap: int) -> List[Document]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        splits = splitter.split_documents(pages)
        for idx, chunk in enumerate(splits):
            chunk.metadata["chunk_id"] = idx
        return splits

    async def embed_document(self, document_id: int, file_path: str, chunk_size: int = None, chunk_overlap: int = None) -> EmbedResponse:
        start_time = time.time()

        c_size = chunk_size or self.settings.CHUNK_SIZE
        c_overlap = chunk_overlap or self.settings.CHUNK_OVERLAP

        logger.info(f"Extracting text for document {document_id} from {file_path}")
        try:
            pages = self._extract_text_from_pdf(file_path)
        except FileNotFoundError as e:
            raise ValueError(str(e))

        logger.info(f"Chunking document {document_id}")
        chunks = self._chunk_text(pages, c_size, c_overlap)

        if not chunks:
            return EmbedResponse(
                message=(
                    "No extractable text found. This PDF may be scanned/image-only. "
                    "Upload a text-based PDF or run OCR first."
                ),
                document_id=document_id,
                total_chunks=0,
                collection_name="documents",
                processing_time_seconds=time.time() - start_time
            )

        logger.info(f"Generating embeddings for {len(chunks)} chunks")
        texts = [chunk.page_content for chunk in chunks]
        embeddings = self.model.encode(texts).tolist()

        ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "document_id": int(document_id),
                "chunk_id": int(chunk.metadata["chunk_id"]),
                "source": str(chunk.metadata["source"]),
                "page_number": int(chunk.metadata["page"]),
                "section": str(chunk.metadata["section"]),
            }
            for chunk in chunks
        ]

        # Refresh collection handle before write
        self.collection = self.chroma_client.get_or_create_collection(name="documents")

        # Replace any previous chunks for this document to avoid duplicates
        try:
            self.collection.delete(where={"document_id": int(document_id)})
        except Exception as e:
            logger.warning(f"Could not delete old chunks for document {document_id}: {e}")

        logger.info(f"Storing {len(chunks)} chunks in ChromaDB")
        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )

        processing_time = time.time() - start_time
        logger.info(f"Document {document_id} embedded in {processing_time:.2f}s")

        return EmbedResponse(
            message="Document successfully embedded",
            document_id=document_id,
            total_chunks=len(chunks),
            collection_name="documents",
            processing_time_seconds=processing_time
        )

    async def rebuild_embeddings(self, document_id: int, file_path: str, chunk_size: int = None, chunk_overlap: int = None) -> RebuildResponse:
        logger.info(f"Rebuilding embeddings for document {document_id}")
        result = await self.embed_document(document_id, file_path, chunk_size, chunk_overlap)
        return RebuildResponse(
            message="Document embeddings rebuilt successfully",
            document_id=document_id,
            total_chunks=result.total_chunks,
            processing_time_seconds=result.processing_time_seconds
        )

    async def delete_collection(self, collection_name: str) -> DeleteCollectionResponse:
        self.chroma_client.delete_collection(name=collection_name)
        if collection_name == "documents":
            self.collection = self.chroma_client.create_collection(name="documents")
        return DeleteCollectionResponse(message="Collection deleted", collection_name=collection_name)

    async def list_collections(self) -> CollectionListResponse:
        collections = self.chroma_client.list_collections()
        res = []
        for c in collections:
            res.append(CollectionInfo(name=c.name, count=c.count(), metadata=c.metadata))
        return CollectionListResponse(collections=res)

    async def get_status(self) -> EmbeddingStatusResponse:
        collections = self.chroma_client.list_collections()
        total_docs = sum(c.count() for c in collections)
        return EmbeddingStatusResponse(
            model_name=self.settings.EMBEDDING_MODEL,
            model_loaded=True,
            chroma_path=self.chroma_path,
            total_collections=len(collections),
            total_documents=total_docs
        )
