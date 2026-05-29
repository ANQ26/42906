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


class Camera(BaseModel):
    camera_id: str
    name: str
    location: str
    rtsp_url: Optional[str] = None
    is_active: bool = True
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    coverage_area: Optional[str] = None


class TrackPoint(BaseModel):
    camera_id: str
    camera_name: str
    location: str
    timestamp: datetime
    bounding_box: Optional[DetectionBox] = None
    confidence: float = 1.0


class PersonTrack(BaseModel):
    track_id: str
    person_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    track_points: List[TrackPoint] = Field(default_factory=list)
    current_camera_id: Optional[str] = None
    status: str = "active"
    risk_score: float = 0.0


class TrackingResult(BaseModel):
    track_id: str
    person_id: str
    from_camera: Camera
    to_camera: Camera
    transition_time: datetime
    confidence: float
    track: PersonTrack


class PredictionInput(BaseModel):
    location: Optional[str] = None
    hours_ahead: int = Field(24, ge=1, le=168)
    model_type: str = "arima"


class RiskPrediction(BaseModel):
    prediction_id: str
    timestamp: datetime
    location: str
    hours_ahead: int
    predicted_risk_level: RiskLevel
    risk_score: float
    confidence: float
    predicted_behaviors: List[Dict[str, Any]] = Field(default_factory=list)
    time_series_data: List[Dict[str, Any]] = Field(default_factory=list)
    warning_message: Optional[str] = None


class PredictionResult(BaseModel):
    predictions: List[RiskPrediction]
    model_info: Dict[str, Any]
    generated_at: datetime


class EmergencyContact(BaseModel):
    contact_id: str
    name: str
    role: str
    phone: str
    email: Optional[str] = None
    department: Optional[str] = None
    is_on_call: bool = True


class EmergencyProcedure(BaseModel):
    procedure_id: str
    name: str
    risk_level: RiskLevel
    behavior_types: List[str] = Field(default_factory=list)
    steps: List[Dict[str, Any]] = Field(default_factory=list)
    contacts: List[EmergencyContact] = Field(default_factory=list)
    is_enabled: bool = True


class EmergencyResponse(BaseModel):
    response_id: str
    alert_id: Optional[str] = None
    procedure_id: str
    procedure_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "in_progress"
    current_step: int = 0
    executed_steps: List[Dict[str, Any]] = Field(default_factory=list)
    notified_contacts: List[str] = Field(default_factory=list)
    operator: Optional[str] = None
    notes: Optional[str] = None


class BehaviorRuleCondition(BaseModel):
    field: str
    operator: str
    value: Any
    unit: Optional[str] = None


class BehaviorRuleAction(BaseModel):
    action_type: str
    parameters: Dict[str, Any] = Field(default_factory=dict)


class BehaviorRule(BaseModel):
    rule_id: str
    name: str
    description: str
    behavior_type: str
    risk_level: RiskLevel
    conditions: List[BehaviorRuleCondition] = Field(default_factory=list)
    actions: List[BehaviorRuleAction] = Field(default_factory=list)
    is_enabled: bool = True
    priority: int = Field(0, ge=0, le=10)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: Optional[str] = None


class RuleEvaluationResult(BaseModel):
    rule_id: str
    rule_name: str
    is_triggered: bool
    matched_conditions: List[int] = Field(default_factory=list)
    triggered_actions: List[BehaviorRuleAction] = Field(default_factory=list)
    evaluation_time: datetime


class PushDevice(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    push_token: str
    user_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)
    last_used: Optional[datetime] = None


class PushMessage(BaseModel):
    message_id: str
    title: str
    body: str
    alert_id: Optional[str] = None
    risk_level: Optional[RiskLevel] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


class PushRecord(BaseModel):
    record_id: str
    message: PushMessage
    device_id: str
    status: str
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0


class PushResult(BaseModel):
    success: bool
    sent_count: int
    failed_count: int
    results: List[PushRecord] = Field(default_factory=list)
