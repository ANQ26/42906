import logging
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Dict, Any

from backend.app.config import settings
from backend.app.routers import alerts, detection
from backend.app.websockets.connection import websocket_manager
from backend.app.services.llm_service import llm_service
from backend.app.utils.retry_utils import (
    global_retry_stats,
    global_rate_limiter,
    global_error_tracker,
    global_circuit_breaker
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    logger.info(f"Data directory: {settings.DATA_DIR}")
    logger.info(f"LLM Service initialized: {llm_service.health_check()['healthy']}")
    
    yield
    
    logger.info("Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(alerts.router)
app.include_router(detection.router)


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": settings.VERSION
    }


@app.get("/api/health/detailed")
async def detailed_health_check() -> Dict[str, Any]:
    llm_health = llm_service.health_check()
    
    return JSONResponse(content={
        "overall_status": "healthy" if llm_health["healthy"] else "degraded",
        "timestamp": datetime.now().isoformat(),
        "version": settings.VERSION,
        "services": {
            "llm_service": {
                "healthy": llm_health["healthy"],
                "client_initialized": llm_health["client_initialized"],
                "fallback_available": llm_health["fallback_available"],
                "config": {
                    "model": llm_health["stats"]["config"]["model"],
                    "api_configured": llm_health["stats"]["config"]["api_configured"],
                    "timeout": llm_health["stats"]["config"]["timeout"],
                    "max_retries": llm_health["stats"]["config"]["max_retries"]
                }
            },
            "rate_limiter": global_rate_limiter.get_stats(),
            "circuit_breaker": global_circuit_breaker.get_status()
        },
        "statistics": {
            "llm_stats": llm_health["stats"]["service_stats"],
            "global_stats": global_retry_stats.get_summary()
        }
    })


@app.get("/api/stats/llm")
async def get_llm_stats() -> Dict[str, Any]:
    return JSONResponse(content={
        "llm_service": llm_service.get_stats(),
        "global_retry": global_retry_stats.get_summary(),
        "rate_limiter": global_rate_limiter.get_stats(),
        "circuit_breaker": global_circuit_breaker.get_status()
    })


@app.get("/api/stats/errors")
async def get_error_stats(last_minutes: int = 60) -> Dict[str, Any]:
    error_stats = await global_error_tracker.get_error_stats(last_minutes)
    return JSONResponse(content={
        "last_minutes": last_minutes,
        "error_statistics": error_stats
    })


@app.post("/api/stats/reset")
async def reset_stats() -> Dict[str, Any]:
    await global_error_tracker.clear_errors()
    return {
        "status": "success",
        "message": "Error statistics cleared",
        "timestamp": datetime.now().isoformat()
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await websocket_manager.handle_message(websocket, data)
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
        await websocket_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket_manager.disconnect(websocket)
