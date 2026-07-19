import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.api.routes import health
from app.core.config import get_settings
from app.core.database import engine

# Without this, app.* module loggers (ai.py's prediction log, email_alert.py's
# send/skip/fail log) default to WARNING and never reach the console --
# uvicorn only configures its OWN loggers (uvicorn/uvicorn.error/uvicorn.access).
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="SafeEdge Intelligence API",
    description="API over the SafeEdge plant safety dataset — zones, telemetry, permits, "
    "maintenance, compound risk events, RAG citations, workers, CCTV, and SCADA/IoT layers. "
    "Read-only except for zone and IoT sensor management (full CRUD).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(health.router)  # unversioned, for load-balancer / infra probes
app.include_router(api_router, prefix="/api/v1")
