import json
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from backend.app.config import settings
from backend.app.models.schemas import Alert, Event, RiskLevel


class JsonStorage:
    def __init__(self):
        self.alerts_file = settings.ALERTS_FILE
        self.events_file = settings.EVENTS_FILE
        self._alerts_lock = asyncio.Lock()
        self._events_lock = asyncio.Lock()
        self._init_files()
    
    def _init_files(self):
        for file_path in [self.alerts_file, self.events_file]:
            if not file_path.exists():
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump([], f, ensure_ascii=False, indent=2)
    
    async def _load_json(self, file_path: Path) -> List[Dict]:
        async with self._alerts_lock if file_path == self.alerts_file else self._events_lock:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data if isinstance(data, list) else []
            except (json.JSONDecodeError, FileNotFoundError):
                return []
    
    async def _save_json(self, file_path: Path, data: List[Dict]):
        async with self._alerts_lock if file_path == self.alerts_file else self._events_lock:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=self._json_default)
    
    def _json_default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        if isinstance(obj, RiskLevel):
            return obj.value
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
    
    def _parse_datetime(self, obj: Dict) -> Dict:
        for key, value in obj.items():
            if isinstance(value, str):
                try:
                    obj[key] = datetime.fromisoformat(value)
                except (ValueError, TypeError):
                    pass
            elif isinstance(value, dict):
                obj[key] = self._parse_datetime(value)
            elif isinstance(value, list):
                obj[key] = [
                    self._parse_datetime(item) if isinstance(item, dict) else item
                    for item in value
                ]
        return obj
    
    async def save_alert(self, alert: Alert) -> Alert:
        alerts = await self._load_json(self.alerts_file)
        alert_dict = alert.model_dump()
        alerts.append(alert_dict)
        await self._save_json(self.alerts_file, alerts)
        return alert
    
    async def get_alerts(
        self,
        risk_level: Optional[RiskLevel] = None,
        behavior_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        is_acknowledged: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Alert]:
        alerts_data = await self._load_json(self.alerts_file)
        alerts = []
        
        for data in reversed(alerts_data):
            data = self._parse_datetime(data)
            alert = Alert(**data)
            
            if risk_level is not None and alert.risk_level != risk_level:
                continue
            if behavior_type is not None and alert.behavior_type != behavior_type:
                continue
            if start_time is not None and alert.timestamp < start_time:
                continue
            if end_time is not None and alert.timestamp > end_time:
                continue
            if is_acknowledged is not None and alert.is_acknowledged != is_acknowledged:
                continue
            
            alerts.append(alert)
            
            if len(alerts) >= offset + limit:
                break
        
        return alerts[offset:offset + limit]
    
    async def get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        alerts_data = await self._load_json(self.alerts_file)
        
        for data in alerts_data:
            data = self._parse_datetime(data)
            if data.get('alert_id') == alert_id:
                return Alert(**data)
        return None
    
    async def update_alert(self, alert_id: str, updates: Dict[str, Any]) -> Optional[Alert]:
        alerts_data = await self._load_json(self.alerts_file)
        
        for i, data in enumerate(alerts_data):
            if data.get('alert_id') == alert_id:
                data.update(updates)
                await self._save_json(self.alerts_file, alerts_data)
                parsed_data = self._parse_datetime(data)
                return Alert(**parsed_data)
        return None
    
    async def save_event(self, event: Event) -> Event:
        events = await self._load_json(self.events_file)
        event_dict = event.model_dump()
        events.append(event_dict)
        await self._save_json(self.events_file, events)
        return event
    
    async def get_events(
        self,
        limit: int = 50,
        offset: int = 0
    ) -> List[Event]:
        events_data = await self._load_json(self.events_file)
        events = []
        
        for data in reversed(events_data):
            data = self._parse_datetime(data)
            event = Event(**data)
            events.append(event)
            
            if len(events) >= offset + limit:
                break
        
        return events[offset:offset + limit]


storage = JsonStorage()
