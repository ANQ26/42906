from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import IntEnum


class RiskLevel(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class DetectionBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    class_name: str


class PersonDetection(BaseModel):
    person_id: str
    box: DetectionBox
    keypoints: Optional[List[Dict[str, float]]] = None
    action: Optional[str] = None


class AbnormalBehavior(BaseModel):
    behavior_id: str
    behavior_name: str
    risk_level: RiskLevel
    description: str
    confidence: float
    involved_persons: List[str] = Field(default_factory=list)
    location: Optional[str] = None


class DetectionResult(BaseModel):
    frame_id: int
    timestamp: datetime = Field(default_factory=datetime.now)
    persons: List[PersonDetection] = Field(default_factory=list)
    abnormal_behaviors: List[AbnormalBehavior] = Field(default_factory=list)
    has_abnormal: bool = False


class SemanticAnalysis(BaseModel):
    risk_level: RiskLevel
    risk_description: str
    suggested_actions: List[str]
    event_summary: str
    raw_analysis: Optional[str] = None


class Alert(BaseModel):
    alert_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    behavior_type: str
    behavior_name: str
    risk_level: RiskLevel
    location: Optional[str] = None
    confidence: float
    semantic_analysis: Optional[SemanticAnalysis] = None
    is_acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    image_path: Optional[str] = None
    video_clip_path: Optional[str] = None
    notes: Optional[str] = None


class Event(BaseModel):
    event_id: str
    alert_ids: List[str]
    start_time: datetime
    end_time: Optional[datetime] = None
    behavior_type: str
    max_risk_level: RiskLevel
    location: Optional[str] = None
    is_resolved: bool = False
    resolution_notes: Optional[str] = None


class AlertStatistics(BaseModel):
    total_alerts: int
    high_risk: int
    medium_risk: int
    low_risk: int
    by_behavior_type: Dict[str, int]
    by_hour: Dict[int, int]


class WebSocketMessage(BaseModel):
    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
