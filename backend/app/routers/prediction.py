from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.app.models.schemas import (
    RiskPrediction, PredictionResult, PredictionInput, RiskLevel
)
from backend.app.services.prediction_service import prediction_service

router = APIRouter(prefix="/api/prediction", tags=["prediction"])


@router.post("/generate", response_model=PredictionResult)
async def generate_prediction(
    location: Optional[str] = None,
    hours_ahead: int = Query(24, ge=1, le=168),
    model_type: str = "arima"
):
    try:
        return await prediction_service.generate_prediction(
            location=location,
            hours_ahead=hours_ahead,
            model_type=model_type
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/history", response_model=List[RiskPrediction])
async def get_prediction_history(
    location: Optional[str] = None,
    risk_level: Optional[int] = Query(None, ge=1, le=3),
    limit: int = Query(50, ge=1, le=500)
):
    risk_enum = RiskLevel(risk_level) if risk_level else None
    return await prediction_service.get_prediction_history(
        location=location,
        risk_level=risk_enum,
        limit=limit
    )


@router.get("/high-risk")
async def get_high_risk_predictions(hours_ahead: int = Query(24, ge=1, le=168)):
    predictions = await prediction_service.get_high_risk_predictions(hours_ahead=hours_ahead)
    return {
        "count": len(predictions),
        "predictions": predictions
    }


@router.get("/{prediction_id}", response_model=RiskPrediction)
async def get_prediction(prediction_id: str):
    prediction = await prediction_service.get_prediction_by_id(prediction_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction


@router.get("/statistics")
async def get_prediction_statistics(days: int = Query(7, ge=1, le=30)):
    return await prediction_service.get_prediction_statistics(days=days)
