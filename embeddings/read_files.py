import os
import PyPDF2 

# Path to the uploads folder from the upload_document microservice
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'upload_document', 'uploads')

def extract_text_from_file(filename: str) -> str:
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found at path: {file_path}")
        
    _, ext = os.path.splitext(file_path)
    text = "" 
    if ext.lower() == '.pdf':
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    elif ext.lower() == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
    else: 
        raise ValueError(f"Unsupported file format: {ext}")
    return text

def chunk_text(text: str, chunk_size: int = 500) -> list[str]:
    words = text.split()
    chunks = []
    current_chunk = []
    current_length = 0
    for word in words:
        current_chunk.append(word)
        current_length += len(word) + 1
        if current_length >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_length = 0
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks
