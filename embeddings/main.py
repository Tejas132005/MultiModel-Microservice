import os
import uvicorn
import uuid

from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import chromadb
from sentence_transformers import SentenceTransformer

from read_files import extract_text_from_file, chunk_text

app = FastAPI(title="Embeddings & Semantic Search API")

# Add CORS to allow the frontend on port 8000 to talk to this service on port 8001
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Initialize ChromaDB
chroma_client = chromadb.PersistentClient(path=os.path.join(BASE_DIR, "chroma_db"))
collection = chroma_client.get_or_create_collection(name="documents")

# Initialize SentenceTransformer
print("Loading embedding model...")
embed_model = SentenceTransformer("all-MiniLM-L6-v2")
print("Model loaded.")

@app.post("/api/ask") 
async def ask_question(question: str = Form(...), filename: str = Form(...)):
    """ 
    Endpoint to process the document, create embeddings, and potentially run semantic search.
    """
    try:
        # Extract and chunk text using the read_files module
        try:
            text = extract_text_from_file(filename)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
            
        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from the file or file is empty.")
        
        chunks = chunk_text(text)
        
        # Generate embeddings
        embeddings = embed_model.encode(chunks).tolist()
        
        # Store in ChromaDB
        ids = [f"{filename}_{uuid.uuid4()}" for _ in range(len(chunks))]
        metadatas = [{"filename": filename} for _ in range(len(chunks))]
        
        collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )
        
        file_url = f"http://localhost:8000/api/read_files/{filename}"
        answer = f"Microservice successfully processed and embedded '{filename}'. Extracted {len(chunks)} chunks.\n\nReady for semantic search! (File served by upload_document at {file_url})"
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    
    return {
        "question": question,
        "filename": filename,
        "answer": answer
    } 

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=True)
