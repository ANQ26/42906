from fastapi import APIRouter, Query, HTTPException, Body
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.app.models.schemas import (
    PushDevice, PushMessage, PushRecord, PushResult, RiskLevel
)
from backend.app.services.push_service import push_service

router = APIRouter(prefix="/api/push", tags=["push"])


@router.get("/devices", response_model=List[PushDevice])
async def get_devices(
    is_active: Optional[bool] = None,
    user_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500)
):
    return await push_service.get_devices(
        is_active=is_active,
        user_id=user_id
    )


@router.post("/devices/register", response_model=PushDevice)
async def register_device(
    device_name: str,
    device_type: str,
    push_token: str,
    user_id: Optional[str] = None
):
    return await push_service.register_device(
        device_name=device_name,
        device_type=device_type,
        push_token=push_token,
        user_id=user_id
    )


@router.post("/devices/{device_id}/unregister")
async def unregister_device(device_id: str):
    success = await push_service.unregister_device(device_id)
    if not success:
        raise HTTPException(status_code=404, detail="Device not found")
    return {"status": "success", "message": "Device unregistered"}


@router.put("/devices/{device_id}", response_model=PushDevice)
async def update_device(device_id: str, updates: Dict[str, Any] = Body(...)):
    device = await push_service.update_device(device_id, updates)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("/send/all", response_model=PushResult)
async def push_to_all(
    title: str,
    body: str,
    alert_id: Optional[str] = None,
    risk_level: Optional[int] = Query(None, ge=1, le=3)
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    message = await push_service.create_message(
        title=title,
        body=body,
        alert_id=alert_id,
        risk_level=risk_enum
    )
    return await push_service.push_to_all_devices(message)


@router.post("/send/{device_id}", response_model=PushResult)
async def push_to_device(
    device_id: str,
    title: str,
    body: str,
    alert_id: Optional[str] = None,
    risk_level: Optional[int] = Query(None, ge=1, le=3)
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    message = await push_service.create_message(
        title=title,
        body=body,
        alert_id=alert_id,
        risk_level=risk_enum
    )
    return await push_service.push_to_device(message, device_id)


@router.post("/send/user/{user_id}", response_model=PushResult)
async def push_to_user(
    user_id: str,
    title: str,
    body: str,
    alert_id: Optional[str] = None,
    risk_level: Optional[int] = Query(None, ge=1, le=3)
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    message = await push_service.create_message(
        title=title,
        body=body,
        alert_id=alert_id,
        risk_level=risk_enum
    )
    return await push_service.push_to_user(message, user_id)


@router.post("/queue/all")
async def queue_push_to_all(
    title: str,
    body: str,
    alert_id: Optional[str] = None,
    risk_level: Optional[int] = Query(None, ge=1, le=3)
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    message = await push_service.create_message(
        title=title,
        body=body,
        alert_id=alert_id,
        risk_level=risk_enum
    )
    await push_service.queue_push(message)
    return {"status": "queued", "message_id": message.message_id}


@router.get("/records", response_model=List[PushRecord])
async def get_push_records(
    status: Optional[str] = None,
    device_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500)
):
    return await push_service.get_push_records(
        status=status,
        device_id=device_id,
        limit=limit
    )


@router.get("/statistics")
async def get_push_statistics(days: int = Query(7, ge=1, le=30)):
    return await push_service.get_push_statistics(days=days)


@router.get("/test")
async def test_push_service():
    return push_service.test_connection()
