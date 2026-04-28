from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.logging import setup_logging, logger
from app.db.database import init_db
from app.routers import chat, metrics, alerts
from app.services.anomaly import ensure_model_ready


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting up...")
    await init_db()
    await ensure_model_ready()
    logger.info("Ready")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Intelligent Business Advisor",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(metrics.router)
app.include_router(alerts.router)


@app.get("/health")
async def health():
    return {"status": "ok"}