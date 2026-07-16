import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from graph_service.routers import chat

app = FastAPI(title="Graph Orchestration Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8006, reload=True)
