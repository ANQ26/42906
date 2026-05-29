import json
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
from backend.app.config import settings
from backend.app.models.schemas import (
    Alert, Event, RiskLevel,
    Camera, PersonTrack, RiskPrediction,
    BehaviorRule, EmergencyProcedure, EmergencyResponse,
    PushDevice, PushRecord
)


class JsonStorage:
    def __init__(self):
        self.alerts_file = settings.ALERTS_FILE
        self.events_file = settings.EVENTS_FILE
        self.cameras_file = settings.CAMERAS_FILE
        self.tracks_file = settings.TRACKS_FILE
        self.predictions_file = settings.PREDICTIONS_FILE
        self.rules_file = settings.RULES_FILE
        self.emergency_procedures_file = settings.EMERGENCY_PROCEDURES_FILE
        self.emergency_responses_file = settings.EMERGENCY_RESPONSES_FILE
        self.push_devices_file = settings.PUSH_DEVICES_FILE
        self.push_records_file = settings.PUSH_RECORDS_FILE
        
        self._alerts_lock = asyncio.Lock()
        self._events_lock = asyncio.Lock()
        self._cameras_lock = asyncio.Lock()
        self._tracks_lock = asyncio.Lock()
        self._predictions_lock = asyncio.Lock()
        self._rules_lock = asyncio.Lock()
        self._emergency_lock = asyncio.Lock()
        self._push_lock = asyncio.Lock()
        
        self._init_files()
    
    def _init_files(self):
        all_files = [
            self.alerts_file, self.events_file, self.cameras_file,
            self.tracks_file, self.predictions_file, self.rules_file,
            self.emergency_procedures_file, self.emergency_responses_file,
            self.push_devices_file, self.push_records_file
        ]
        for file_path in all_files:
            if not file_path.exists():
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump([], f, ensure_ascii=False, indent=2)
        
        self._init_default_cameras_sync()
    
    def _init_default_cameras_sync(self):
        try:
            with open(self.cameras_file, 'r', encoding='utf-8') as f:
                cameras = json.load(f)
            if not cameras:
                default_cameras = settings.CAMERAS
                with open(self.cameras_file, 'w', encoding='utf-8') as f:
                    json.dump(default_cameras, f, ensure_ascii=False, indent=2, default=self._json_default)
        except (json.JSONDecodeError, FileNotFoundError):
            default_cameras = settings.CAMERAS
            with open(self.cameras_file, 'w', encoding='utf-8') as f:
                json.dump(default_cameras, f, ensure_ascii=False, indent=2, default=self._json_default)
    
    def _get_lock_for_file(self, file_path: Path):
        lock_map = {
            self.alerts_file: self._alerts_lock,
            self.events_file: self._events_lock,
            self.cameras_file: self._cameras_lock,
            self.tracks_file: self._tracks_lock,
            self.predictions_file: self._predictions_lock,
            self.rules_file: self._rules_lock,
            self.emergency_procedures_file: self._emergency_lock,
            self.emergency_responses_file: self._emergency_lock,
            self.push_devices_file: self._push_lock,
            self.push_records_file: self._push_lock,
        }
        return lock_map.get(file_path, self._alerts_lock)
    
    async def _load_json(self, file_path: Path) -> List[Dict]:
        lock = self._get_lock_for_file(file_path)
        async with lock:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data if isinstance(data, list) else []
            except (json.JSONDecodeError, FileNotFoundError):
                return []
    
    async def _save_json(self, file_path: Path, data: List[Dict]):
        lock = self._get_lock_for_file(file_path)
        async with lock:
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
    
    async def get_cameras(self, is_active: Optional[bool] = None) -> List[Camera]:
        cameras_data = await self._load_json(self.cameras_file)
        cameras = []
        for data in cameras_data:
            data = self._parse_datetime(data)
            camera = Camera(**data)
            if is_active is not None and camera.is_active != is_active:
                continue
            cameras.append(camera)
        return cameras
    
    async def get_camera_by_id(self, camera_id: str) -> Optional[Camera]:
        cameras_data = await self._load_json(self.cameras_file)
        for data in cameras_data:
            data = self._parse_datetime(data)
            if data.get('camera_id') == camera_id:
                return Camera(**data)
        return None
    
    async def save_track(self, track: PersonTrack) -> PersonTrack:
        tracks = await self._load_json(self.tracks_file)
        track_dict = track.model_dump()
        tracks.append(track_dict)
        await self._save_json(self.tracks_file, tracks)
        return track
    
    async def get_tracks(
        self,
        person_id: Optional[str] = None,
        status: Optional[str] = None,
        start_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PersonTrack]:
        tracks_data = await self._load_json(self.tracks_file)
        tracks = []
        for data in reversed(tracks_data):
            data = self._parse_datetime(data)
            track = PersonTrack(**data)
            if person_id is not None and track.person_id != person_id:
                continue
            if status is not None and track.status != status:
                continue
            if start_time is not None and track.start_time < start_time:
                continue
            tracks.append(track)
            if len(tracks) >= offset + limit:
                break
        return tracks[offset:offset + limit]
    
    async def get_track_by_id(self, track_id: str) -> Optional[PersonTrack]:
        tracks_data = await self._load_json(self.tracks_file)
        for data in tracks_data:
            data = self._parse_datetime(data)
            if data.get('track_id') == track_id:
                return PersonTrack(**data)
        return None
    
    async def update_track(self, track_id: str, updates: Dict[str, Any]) -> Optional[PersonTrack]:
        tracks_data = await self._load_json(self.tracks_file)
        for i, data in enumerate(tracks_data):
            if data.get('track_id') == track_id:
                data.update(updates)
                await self._save_json(self.tracks_file, tracks_data)
                parsed_data = self._parse_datetime(data)
                return PersonTrack(**parsed_data)
        return None
    
    async def save_prediction(self, prediction: RiskPrediction) -> RiskPrediction:
        predictions = await self._load_json(self.predictions_file)
        pred_dict = prediction.model_dump()
        predictions.append(pred_dict)
        await self._save_json(self.predictions_file, predictions)
        return prediction
    
    async def get_predictions(
        self,
        location: Optional[str] = None,
        risk_level: Optional[RiskLevel] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[RiskPrediction]:
        predictions_data = await self._load_json(self.predictions_file)
        predictions = []
        for data in reversed(predictions_data):
            data = self._parse_datetime(data)
            prediction = RiskPrediction(**data)
            if location is not None and prediction.location != location:
                continue
            if risk_level is not None and prediction.predicted_risk_level != risk_level:
                continue
            predictions.append(prediction)
            if len(predictions) >= offset + limit:
                break
        return predictions[offset:offset + limit]
    
    async def save_rule(self, rule: BehaviorRule) -> BehaviorRule:
        rules = await self._load_json(self.rules_file)
        rule_dict = rule.model_dump()
        rules.append(rule_dict)
        await self._save_json(self.rules_file, rules)
        return rule
    
    async def get_rules(
        self,
        behavior_type: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[BehaviorRule]:
        rules_data = await self._load_json(self.rules_file)
        rules = []
        for data in reversed(rules_data):
            data = self._parse_datetime(data)
            rule = BehaviorRule(**data)
            if behavior_type is not None and rule.behavior_type != behavior_type:
                continue
            if is_enabled is not None and rule.is_enabled != is_enabled:
                continue
            rules.append(rule)
            if len(rules) >= offset + limit:
                break
        return rules[offset:offset + limit]
    
    async def get_rule_by_id(self, rule_id: str) -> Optional[BehaviorRule]:
        rules_data = await self._load_json(self.rules_file)
        for data in rules_data:
            data = self._parse_datetime(data)
            if data.get('rule_id') == rule_id:
                return BehaviorRule(**data)
        return None
    
    async def update_rule(self, rule_id: str, updates: Dict[str, Any]) -> Optional[BehaviorRule]:
        rules_data = await self._load_json(self.rules_file)
        for i, data in enumerate(rules_data):
            if data.get('rule_id') == rule_id:
                data.update(updates)
                data['updated_at'] = datetime.now().isoformat()
                await self._save_json(self.rules_file, rules_data)
                parsed_data = self._parse_datetime(data)
                return BehaviorRule(**parsed_data)
        return None
    
    async def delete_rule(self, rule_id: str) -> bool:
        rules_data = await self._load_json(self.rules_file)
        for i, data in enumerate(rules_data):
            if data.get('rule_id') == rule_id:
                rules_data.pop(i)
                await self._save_json(self.rules_file, rules_data)
                return True
        return False
    
    async def save_emergency_procedure(self, procedure: EmergencyProcedure) -> EmergencyProcedure:
        procedures = await self._load_json(self.emergency_procedures_file)
        proc_dict = procedure.model_dump()
        procedures.append(proc_dict)
        await self._save_json(self.emergency_procedures_file, procedures)
        return procedure
    
    async def get_emergency_procedures(
        self,
        risk_level: Optional[RiskLevel] = None,
        is_enabled: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[EmergencyProcedure]:
        procedures_data = await self._load_json(self.emergency_procedures_file)
        procedures = []
        for data in reversed(procedures_data):
            data = self._parse_datetime(data)
            procedure = EmergencyProcedure(**data)
            if risk_level is not None and procedure.risk_level != risk_level:
                continue
            if is_enabled is not None and procedure.is_enabled != is_enabled:
                continue
            procedures.append(procedure)
            if len(procedures) >= offset + limit:
                break
        return procedures[offset:offset + limit]
    
    async def get_emergency_procedure_by_id(self, procedure_id: str) -> Optional[EmergencyProcedure]:
        procedures_data = await self._load_json(self.emergency_procedures_file)
        for data in procedures_data:
            data = self._parse_datetime(data)
            if data.get('procedure_id') == procedure_id:
                return EmergencyProcedure(**data)
        return None
    
    async def update_emergency_procedure(self, procedure_id: str, updates: Dict[str, Any]) -> Optional[EmergencyProcedure]:
        procedures_data = await self._load_json(self.emergency_procedures_file)
        for i, data in enumerate(procedures_data):
            if data.get('procedure_id') == procedure_id:
                data.update(updates)
                await self._save_json(self.emergency_procedures_file, procedures_data)
                parsed_data = self._parse_datetime(data)
                return EmergencyProcedure(**parsed_data)
        return None
    
    async def save_emergency_response(self, response: EmergencyResponse) -> EmergencyResponse:
        responses = await self._load_json(self.emergency_responses_file)
        resp_dict = response.model_dump()
        responses.append(resp_dict)
        await self._save_json(self.emergency_responses_file, responses)
        return response
    
    async def get_emergency_responses(
        self,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[EmergencyResponse]:
        responses_data = await self._load_json(self.emergency_responses_file)
        responses = []
        for data in reversed(responses_data):
            data = self._parse_datetime(data)
            response = EmergencyResponse(**data)
            if status is not None and response.status != status:
                continue
            responses.append(response)
            if len(responses) >= offset + limit:
                break
        return responses[offset:offset + limit]
    
    async def get_emergency_response_by_id(self, response_id: str) -> Optional[EmergencyResponse]:
        responses_data = await self._load_json(self.emergency_responses_file)
        for data in responses_data:
            data = self._parse_datetime(data)
            if data.get('response_id') == response_id:
                return EmergencyResponse(**data)
        return None
    
    async def update_emergency_response(self, response_id: str, updates: Dict[str, Any]) -> Optional[EmergencyResponse]:
        responses_data = await self._load_json(self.emergency_responses_file)
        for i, data in enumerate(responses_data):
            if data.get('response_id') == response_id:
                data.update(updates)
                await self._save_json(self.emergency_responses_file, responses_data)
                parsed_data = self._parse_datetime(data)
                return EmergencyResponse(**parsed_data)
        return None
    
    async def save_push_device(self, device: PushDevice) -> PushDevice:
        devices = await self._load_json(self.push_devices_file)
        device_dict = device.model_dump()
        
        for i, existing in enumerate(devices):
            if existing.get('device_id') == device.device_id or existing.get('push_token') == device.push_token:
                devices[i] = device_dict
                await self._save_json(self.push_devices_file, devices)
                return device
        
        devices.append(device_dict)
        await self._save_json(self.push_devices_file, devices)
        return device
    
    async def get_push_devices(
        self,
        is_active: Optional[bool] = None,
        user_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PushDevice]:
        devices_data = await self._load_json(self.push_devices_file)
        devices = []
        for data in reversed(devices_data):
            data = self._parse_datetime(data)
            device = PushDevice(**data)
            if is_active is not None and device.is_active != is_active:
                continue
            if user_id is not None and device.user_id != user_id:
                continue
            devices.append(device)
            if len(devices) >= offset + limit:
                break
        return devices[offset:offset + limit]
    
    async def update_push_device(self, device_id: str, updates: Dict[str, Any]) -> Optional[PushDevice]:
        devices_data = await self._load_json(self.push_devices_file)
        for i, data in enumerate(devices_data):
            if data.get('device_id') == device_id:
                data.update(updates)
                data['last_used'] = datetime.now().isoformat()
                await self._save_json(self.push_devices_file, devices_data)
                parsed_data = self._parse_datetime(data)
                return PushDevice(**parsed_data)
        return None
    
    async def save_push_record(self, record: PushRecord) -> PushRecord:
        records = await self._load_json(self.push_records_file)
        record_dict = record.model_dump()
        records.append(record_dict)
        await self._save_json(self.push_records_file, records)
        return record
    
    async def get_push_records(
        self,
        status: Optional[str] = None,
        device_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PushRecord]:
        records_data = await self._load_json(self.push_records_file)
        records = []
        for data in reversed(records_data):
            data = self._parse_datetime(data)
            record = PushRecord(**data)
            if status is not None and record.status != status:
                continue
            if device_id is not None and record.device_id != device_id:
                continue
            records.append(record)
            if len(records) >= offset + limit:
                break
        return records[offset:offset + limit]


storage = JsonStorage()
