from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.app.models.schemas import (
    Camera, PersonTrack, TrackingResult
)
from backend.app.services.tracking_service import tracking_service

router = APIRouter(prefix="/api/tracking", tags=["tracking"])


@router.get("/cameras", response_model=List[Camera])
async def get_cameras(is_active: Optional[bool] = None):
    return await tracking_service.get_cameras()


@router.get("/cameras/{camera_id}", response_model=Camera)
async def get_camera(camera_id: str):
    camera = await tracking_service.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    return camera


@router.get("/tracks", response_model=List[PersonTrack])
async def get_tracks(
    status: Optional[str] = None,
    person_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000)
):
    if person_id:
        return await tracking_service.get_person_track_history(person_id, hours=24)
    return await tracking_service.get_tracks(status=status, limit=limit)


@router.get("/tracks/{track_id}", response_model=PersonTrack)
async def get_track(track_id: str):
    track = await tracking_service.get_track_by_id(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return track


@router.get("/tracks/{track_id}/timeline")
async def get_track_timeline(track_id: str):
    track = await tracking_service.get_track_by_id(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return {"timeline": tracking_service.get_track_timeline(track)}


@router.get("/tracks/{track_id}/heatmap")
async def get_track_heatmap(track_id: str):
    track = await tracking_service.get_track_by_id(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return {"heatmap": tracking_service.get_track_heatmap_data(track)}


@router.post("/simulate", response_model=List[TrackingResult])
async def simulate_tracking():
    return await tracking_service.simulate_tracking()


@router.post("/tracks/{track_id}/end", response_model=PersonTrack)
async def end_track(track_id: str):
    track = await tracking_service.end_track(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return track


@router.get("/statistics")
async def get_tracking_statistics(hours: int = Query(24, ge=1, le=168)):
    return await tracking_service.get_tracking_statistics(hours=hours)


@router.post("/cross-track")
async def cross_camera_track(
    person_id: str,
    from_camera_id: str,
    to_camera_id: str
):
    result = await tracking_service.cross_camera_track(person_id, from_camera_id, to_camera_id)
    if not result:
        raise HTTPException(status_code=400, detail="Failed to perform cross-camera tracking")
    return result
