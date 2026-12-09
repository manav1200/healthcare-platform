import structlog
from fastapi import FastAPI

from libs.common.config import settings

structlog.configure(
    processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()]
)
log = structlog.get_logger()

app = FastAPI(title="rag-svc", version="0.1.0")


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "env": settings.env}


@app.get("/readyz")
def readyz() -> dict:
    # Later: check search index, LLM and database connectivity here
    return {"status": "ready"}
