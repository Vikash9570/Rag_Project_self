from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.api import ask, upload
from backend.app.config import settings
from backend.app.mcp.server import mcp_app, mcp_server

# for testing purpose
from backend.app.test_api import test_upload
from backend.app.test_api import test_ask
from backend.app.test_api import test_evaluation

settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.vector_db_dir.mkdir(parents=True, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_server.session_manager.run():
        yield


app = FastAPI(title="RAG End to End", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(upload.router)
app.include_router(ask.router)

app.mount("/", mcp_app)



# -------------------------------
# for reaching
    # http://localhost:8000/api/rag/ask	
    # http://localhost:8000/mcp
# for running server locally
# uv run uvicorn backend.app.main:app --reload --port 8000

# for testing purpose

# app.include_router(test_upload.router)
# app.include_router(test_ask.router)
# app.include_router(test_evaluation.router)