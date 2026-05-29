from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from datetime import datetime
from backend.app.models.schemas import Alert, RiskLevel, AlertStatistics
from backend.app.utils.storage import storage
from backend.app.services.alert_service import alert_service

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/", response_model=List[Alert])
async def get_alerts(
    risk_level: Optional[int] = Query(None, ge=1, le=3),
    behavior_type: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    is_acknowledged: Optional[bool] = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    start_dt = None
    end_dt = None
    
    if start_time:
        try:
            start_dt = datetime.fromisoformat(start_time)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_time format")
    
    if end_time:
        try:
            end_dt = datetime.fromisoformat(end_time)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_time format")
    
    risk_enum = RiskLevel(risk_level) if risk_level else None
    
    alerts = await storage.get_alerts(
        risk_level=risk_enum,
        behavior_type=behavior_type,
        start_time=start_dt,
        end_time=end_dt,
        is_acknowledged=is_acknowledged,
        limit=limit,
        offset=offset
    )
    
    return alerts


@router.get("/statistics", response_model=AlertStatistics)
async def get_alert_statistics(days: int = Query(7, ge=1, le=30)):
    return await alert_service.get_statistics(days=days)


@router.get("/{alert_id}", response_model=Alert)
async def get_alert(alert_id: str):
    alert = await storage.get_alert_by_id(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.put("/{alert_id}/acknowledge", response_model=Alert)
async def acknowledge_alert(alert_id: str):
    alert = await storage.get_alert_by_id(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    updated_alert = await storage.update_alert(
        alert_id,
        {
            "is_acknowledged": True,
            "acknowledged_at": datetime.now().isoformat()
        }
    )
    
    return updated_alert


@router.put("/{alert_id}/notes", response_model=Alert)
async def update_alert_notes(alert_id: str, notes: str):
    alert = await storage.get_alert_by_id(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    updated_alert = await storage.update_alert(
        alert_id,
        {"notes": notes}
    )
    
    return updated_alert
