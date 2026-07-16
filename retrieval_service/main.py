import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from retrieval_service.routers import retrieval

app = FastAPI(title="Retrieval Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(retrieval.router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8003, reload=True)
