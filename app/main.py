from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.db.connection import close_db, connect_db
from app.middleware.logging import RequestLoggingMiddleware
from app.services.scheduling import start_scheduler, stop_scheduler

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_db()
    logger.info("Connected to MongoDB")

    await start_scheduler()
    logger.info("Scheduler started")

    yield

    # Shutdown
    await stop_scheduler()
    logger.info("Scheduler stopped")

    await close_db()
    logger.info("Disconnected from MongoDB")


app = FastAPI(
    title="ML-DC: Post-Discharge Care System",
    version="0.1.0",
    lifespan=lifespan,
)

# Middleware (order matters — outermost runs first)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
