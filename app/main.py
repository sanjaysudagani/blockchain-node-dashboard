from __future__ import annotations

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.config import load_settings
from app.logger import configure_logging
from app.service import BlockchainNodeDashboardService

SETTINGS = load_settings()
configure_logging(SETTINGS.log_level)
SERVICE = BlockchainNodeDashboardService(SETTINGS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    SERVICE.start()
    yield
    SERVICE.stop()


app = FastAPI(title="Blockchain Node Dashboard", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, object]:
    snapshot = SERVICE.snapshot()
    return {
        "status": snapshot["status"],
        "total_endpoints": snapshot["total_endpoints"],
        "up_count": snapshot["up_count"],
        "degraded_count": snapshot["degraded_count"],
        "down_count": snapshot["down_count"],
        "last_run": snapshot["last_run"],
        "last_success": snapshot["last_success"],
        "last_error": snapshot["last_error"],
    }


@app.get("/state")
def state() -> dict[str, object]:
    return SERVICE.snapshot()


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    uvicorn.run(app, host=SETTINGS.api_host, port=SETTINGS.api_port)
