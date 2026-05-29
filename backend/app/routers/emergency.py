from fastapi import APIRouter, Query, HTTPException, Body
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.app.models.schemas import (
    EmergencyProcedure, EmergencyResponse, RiskLevel
)
from backend.app.services.emergency_service import emergency_service

router = APIRouter(prefix="/api/emergency", tags=["emergency"])


@router.get("/procedures", response_model=List[EmergencyProcedure])
async def get_procedures(
    risk_level: Optional[int] = Query(None, ge=1, le=3),
    is_enabled: Optional[bool] = None
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    return await emergency_service.get_procedures(
        risk_level=risk_enum,
        is_enabled=is_enabled
    )


@router.get("/procedures/{procedure_id}", response_model=EmergencyProcedure)
async def get_procedure(procedure_id: str):
    procedure = await emergency_service.get_procedure_by_id(procedure_id)
    if not procedure:
        raise HTTPException(status_code=404, detail="Procedure not found")
    return procedure


@router.post("/procedures", response_model=EmergencyProcedure)
async def create_procedure(procedure: EmergencyProcedure):
    return await emergency_service.create_procedure(procedure)


@router.put("/procedures/{procedure_id}", response_model=EmergencyProcedure)
async def update_procedure(procedure_id: str, updates: Dict[str, Any] = Body(...)):
    procedure = await emergency_service.update_procedure(procedure_id, updates)
    if not procedure:
        raise HTTPException(status_code=404, detail="Procedure not found")
    return procedure


@router.post("/trigger")
async def trigger_emergency(
    procedure_id: str,
    alert_id: Optional[str] = None,
    operator: Optional[str] = None
):
    response = await emergency_service.trigger_emergency_response(
        procedure_id=procedure_id,
        alert_id=alert_id,
        operator=operator
    )
    if not response:
        raise HTTPException(status_code=400, detail="Failed to trigger emergency response")
    return response


@router.get("/responses/active", response_model=List[EmergencyResponse])
async def get_active_responses():
    return await emergency_service.get_active_responses()


@router.get("/responses/history", response_model=List[EmergencyResponse])
async def get_response_history(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500)
):
    return await emergency_service.get_response_history(status=status, limit=limit)


@router.get("/responses/{response_id}", response_model=EmergencyResponse)
async def get_response(response_id: str):
    response = await emergency_service.get_response_by_id(response_id)
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    return response


@router.put("/responses/{response_id}/status", response_model=EmergencyResponse)
async def update_response_status(
    response_id: str,
    status: str,
    notes: Optional[str] = None
):
    response = await emergency_service.update_response_status(response_id, status, notes)
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    return response


@router.post("/responses/{response_id}/notes", response_model=EmergencyResponse)
async def add_response_note(response_id: str, note: str = Body(..., embed=True)):
    response = await emergency_service.add_note_to_response(response_id, note)
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    return response


@router.get("/statistics")
async def get_emergency_statistics(days: int = Query(7, ge=1, le=30)):
    return await emergency_service.get_emergency_statistics(days=days)
