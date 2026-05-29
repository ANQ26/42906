from fastapi import APIRouter
from typing import List
from backend.app.models.schemas import DetectionResult
from backend.app.services.detection_service import detection_service

router = APIRouter(prefix="/api/detection", tags=["detection"])


@router.get("/test", response_model=DetectionResult)
async def test_detection():
    result = await detection_service.detect_frame()
    return result


@router.get("/batch", response_model=List[DetectionResult])
async def batch_detection(count: int = 10):
    results = await detection_service.detect_batch(count=count)
    return results


@router.get("/behaviors")
async def get_behavior_types():
    from backend.app.config import settings
    return {
        "behaviors": settings.ABNORMAL_BEHAVIORS
    }
