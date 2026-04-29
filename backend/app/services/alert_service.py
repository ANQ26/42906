import asyncio
import uuid
from datetime import datetime
from typing import Optional, List
from backend.app.config import settings
from backend.app.models.schemas import (
    Alert,
    AbnormalBehavior,
    SemanticAnalysis,
    RiskLevel,
    AlertStatistics
)
from backend.app.utils.storage import storage
from backend.app.services.llm_service import llm_service


class AlertService:
    def __init__(self):
        self._last_alerts: dict = {}
        self._active_websockets: List = []
    
    def _generate_alert_id(self) -> str:
        return f"alert_{uuid.uuid4().hex[:12]}"
    
    def _should_create_alert(self, behavior: AbnormalBehavior) -> bool:
        if behavior.behavior_id in self._last_alerts:
            last_time = self._last_alerts[behavior.behavior_id]
            time_diff = (datetime.now() - last_time).total_seconds()
            if time_diff < settings.ALERT_COOLDOWN_SECONDS:
                return False
        
        if behavior.confidence < settings.DETECTION_CONFIDENCE_THRESHOLD:
            return False
        
        return True
    
    async def create_alert(
        self,
        behavior: AbnormalBehavior,
        semantic_analysis: Optional[SemanticAnalysis] = None
    ) -> Optional[Alert]:
        if not self._should_create_alert(behavior):
            return None
        
        if semantic_analysis is None:
            semantic_analysis = await llm_service.analyze_behavior(behavior)
        
        alert = Alert(
            alert_id=self._generate_alert_id(),
            timestamp=datetime.now(),
            behavior_type=behavior.behavior_id,
            behavior_name=behavior.behavior_name,
            risk_level=behavior.risk_level,
            location=behavior.location,
            confidence=behavior.confidence,
            semantic_analysis=semantic_analysis,
            is_acknowledged=False
        )
        
        self._last_alerts[behavior.behavior_id] = datetime.now()
        
        await storage.save_alert(alert)
        
        await self._notify_websockets(alert)
        
        return alert
    
    async def _notify_websockets(self, alert: Alert):
        for ws in self._active_websockets:
            try:
                await ws.send_json({
                    "type": "new_alert",
                    "data": alert.model_dump(mode="json")
                })
            except Exception:
                pass
    
    def register_websocket(self, websocket):
        if websocket not in self._active_websockets:
            self._active_websockets.append(websocket)
    
    def unregister_websocket(self, websocket):
        if websocket in self._active_websockets:
            self._active_websockets.remove(websocket)
    
    async def get_statistics(self, days: int = 7) -> AlertStatistics:
        from datetime import timedelta
        
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)
        
        alerts = await storage.get_alerts(
            start_time=start_time,
            end_time=end_time,
            limit=10000
        )
        
        total_alerts = len(alerts)
        high_risk = sum(1 for a in alerts if a.risk_level == RiskLevel.HIGH)
        medium_risk = sum(1 for a in alerts if a.risk_level == RiskLevel.MEDIUM)
        low_risk = sum(1 for a in alerts if a.risk_level == RiskLevel.LOW)
        
        by_behavior_type = {}
        for alert in alerts:
            by_behavior_type[alert.behavior_name] = by_behavior_type.get(alert.behavior_name, 0) + 1
        
        by_hour = {h: 0 for h in range(24)}
        for alert in alerts:
            hour = alert.timestamp.hour
            by_hour[hour] = by_hour.get(hour, 0) + 1
        
        return AlertStatistics(
            total_alerts=total_alerts,
            high_risk=high_risk,
            medium_risk=medium_risk,
            low_risk=low_risk,
            by_behavior_type=by_behavior_type,
            by_hour=by_hour
        )


alert_service = AlertService()
