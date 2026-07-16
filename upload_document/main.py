import os
import shutil
import uvicorn

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Upload Document API")

UPLOAD_DIR = 'uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """
    Renders the main page.
    """
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Endpoint to upload a document.
    """ 
    file_path = os.path.join(BASE_DIR, UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")
    
    return {"message": "File uploaded successfully", "filename": file.filename, "file_path": file_path}

@app.get("/api/read_files/{filename}")
async def read_file(filename: str):
    """
    Endpoint to retrieve an uploaded file in real-time.
    """
    file_path = os.path.join(BASE_DIR, UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)