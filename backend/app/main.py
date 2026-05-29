import logging
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Dict, Any

from backend.app.config import settings
from backend.app.routers import alerts, detection, tracking, prediction, emergency, rules, push
from backend.app.websockets.connection import websocket_manager
from backend.app.services.llm_service import llm_service
from backend.app.services.tracking_service import tracking_service
from backend.app.services.prediction_service import prediction_service
from backend.app.services.emergency_service import emergency_service
from backend.app.services.rules_service import rules_service
from backend.app.services.push_service import push_service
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
    logger.info(f"Tracking Service initialized")
    logger.info(f"Prediction Service initialized")
    logger.info(f"Emergency Service initialized")
    logger.info(f"Rules Service initialized")
    logger.info(f"Push Service initialized: {push_service.test_connection()['service_enabled']}")
    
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
app.include_router(tracking.router)
app.include_router(prediction.router)
app.include_router(emergency.router)
app.include_router(rules.router)
app.include_router(push.router)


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
    push_health = push_service.test_connection()
    tracking_stats = await tracking_service.get_tracking_statistics(hours=1)
    rule_stats = await rules_service.get_rule_statistics(days=1)
    
    cameras = await tracking_service.get_cameras()
    active_cameras = len([c for c in cameras if c.is_active])
    
    active_emergency = await emergency_service.get_active_responses()
    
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
            "tracking_service": {
                "healthy": True,
                "total_cameras": len(cameras),
                "active_cameras": active_cameras,
                "active_tracks": tracking_stats["active_tracks"]
            },
            "prediction_service": {
                "healthy": True,
                "model_type": settings.PREDICTION_MODEL_TYPE,
                "default_hours_ahead": settings.PREDICTION_DEFAULT_HOURS_AHEAD
            },
            "emergency_service": {
                "healthy": True,
                "active_responses": len(active_emergency),
                "auto_trigger_risk_level": settings.EMERGENCY_AUTO_TRIGGER_RISK_LEVEL
            },
            "rules_service": {
                "healthy": settings.RULE_ENGINE_ENABLED,
                "total_rules": rule_stats["total_rules"],
                "enabled_rules": rule_stats["enabled_rules"]
            },
            "push_service": {
                "healthy": push_health["service_enabled"],
                "active_devices": push_health["active_devices"],
                "queue_size": push_health["queue_size"]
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
