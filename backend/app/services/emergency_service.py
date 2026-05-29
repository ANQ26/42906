import asyncio
import uuid
import random
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from collections import defaultdict

from backend.app.config import settings
from backend.app.models.schemas import (
    EmergencyContact, EmergencyProcedure, EmergencyResponse,
    RiskLevel, Alert
)
from backend.app.utils.storage import storage


class EmergencyService:
    def __init__(self):
        self._active_responses: Dict[str, EmergencyResponse] = {}
        self._auto_trigger_risk_level = settings.EMERGENCY_AUTO_TRIGGER_RISK_LEVEL
        self._init_default_procedures()
    
    def _generate_procedure_id(self) -> str:
        return f"proc_{uuid.uuid4().hex[:12]}"
    
    def _generate_response_id(self) -> str:
        return f"resp_{uuid.uuid4().hex[:12]}"
    
    def _generate_contact_id(self) -> str:
        return f"contact_{uuid.uuid4().hex[:8]}"
    
    def _init_default_procedures(self):
        self._ensure_default_procedures_sync()
    
    def _ensure_default_procedures_sync(self):
        try:
            import json
            with open(settings.EMERGENCY_PROCEDURES_FILE, 'r', encoding='utf-8') as f:
                procedures = json.load(f)
            if not procedures:
                default_procedures = self._get_default_procedures()
                proc_data = []
                for proc in default_procedures:
                    proc_dict = proc.model_dump()
                    for key, value in proc_dict.items():
                        if isinstance(value, datetime):
                            proc_dict[key] = value.isoformat()
                        elif isinstance(value, RiskLevel):
                            proc_dict[key] = value.value
                    proc_data.append(proc_dict)
                with open(settings.EMERGENCY_PROCEDURES_FILE, 'w', encoding='utf-8') as f:
                    json.dump(proc_data, f, ensure_ascii=False, indent=2)
        except (json.JSONDecodeError, FileNotFoundError):
            default_procedures = self._get_default_procedures()
            proc_data = []
            for proc in default_procedures:
                proc_dict = proc.model_dump()
                for key, value in proc_dict.items():
                    if isinstance(value, datetime):
                        proc_dict[key] = value.isoformat()
                    elif isinstance(value, RiskLevel):
                        proc_dict[key] = value.value
                proc_data.append(proc_dict)
            with open(settings.EMERGENCY_PROCEDURES_FILE, 'w', encoding='utf-8') as f:
                json.dump(proc_data, f, ensure_ascii=False, indent=2)
    
    async def _ensure_default_procedures(self):
        procedures = await storage.get_emergency_procedures(limit=100)
        if not procedures:
            default_procedures = self._get_default_procedures()
            for proc in default_procedures:
                await storage.save_emergency_procedure(proc)
    
    def _get_default_procedures(self) -> List[EmergencyProcedure]:
        procedures = []
        
        procedures.append(EmergencyProcedure(
            procedure_id=self._generate_procedure_id(),
            name="校园暴力事件应急预案",
            risk_level=RiskLevel.HIGH,
            behavior_types=["fighting", "weapon"],
            steps=[
                {"step_number": 1, "action": "立即启动应急响应", "duration_minutes": 1, "status": "pending"},
                {"step_number": 2, "action": "通知安保人员携带装备前往现场", "duration_minutes": 2, "status": "pending"},
                {"step_number": 3, "action": "通过广播系统发布安全警告", "duration_minutes": 1, "status": "pending"},
                {"step_number": 4, "action": "联系辖区派出所", "duration_minutes": 3, "status": "pending"},
                {"step_number": 5, "action": "通知医护人员待命", "duration_minutes": 2, "status": "pending"},
                {"step_number": 6, "action": "向学校领导汇报情况", "duration_minutes": 5, "status": "pending"},
                {"step_number": 7, "action": "保护现场，保存证据", "duration_minutes": 10, "status": "pending"}
            ],
            contacts=[
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="张保安",
                    role="保安队长",
                    phone="13800138001",
                    department="安保部",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="李主任",
                    role="学生处主任",
                    phone="13800138002",
                    department="学生处",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="王医生",
                    role="校医",
                    phone="13800138003",
                    department="医务室",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="派出所",
                    role="辖区派出所",
                    phone="110",
                    is_on_call=True
                )
            ],
            is_enabled=True
        ))
        
        procedures.append(EmergencyProcedure(
            procedure_id=self._generate_procedure_id(),
            name="人群聚集事件应急预案",
            risk_level=RiskLevel.MEDIUM,
            behavior_types=["crowd"],
            steps=[
                {"step_number": 1, "action": "启动聚集事件响应", "duration_minutes": 1, "status": "pending"},
                {"step_number": 2, "action": "通知安保人员前往现场维持秩序", "duration_minutes": 2, "status": "pending"},
                {"step_number": 3, "action": "检查疏散通道是否畅通", "duration_minutes": 3, "status": "pending"},
                {"step_number": 4, "action": "通过广播引导人群有序疏散", "duration_minutes": 5, "status": "pending"},
                {"step_number": 5, "action": "安排人员在关键路口引导", "duration_minutes": 5, "status": "pending"}
            ],
            contacts=[
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="张保安",
                    role="保安队长",
                    phone="13800138001",
                    department="安保部",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="刘老师",
                    role="后勤主管",
                    phone="13800138004",
                    department="后勤部",
                    is_on_call=True
                )
            ],
            is_enabled=True
        ))
        
        procedures.append(EmergencyProcedure(
            procedure_id=self._generate_procedure_id(),
            name="危险物品事件应急预案",
            risk_level=RiskLevel.HIGH,
            behavior_types=["weapon"],
            steps=[
                {"step_number": 1, "action": "立即锁定嫌疑人位置", "duration_minutes": 1, "status": "pending"},
                {"step_number": 2, "action": "通知武装安保人员前往", "duration_minutes": 2, "status": "pending"},
                {"step_number": 3, "action": "通知附近人员紧急疏散", "duration_minutes": 2, "status": "pending"},
                {"step_number": 4, "action": "联系警方和排爆人员", "duration_minutes": 3, "status": "pending"},
                {"step_number": 5, "action": "建立安全警戒线", "duration_minutes": 5, "status": "pending"},
                {"step_number": 6, "action": "通知家长和学校领导", "duration_minutes": 5, "status": "pending"}
            ],
            contacts=[
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="张保安",
                    role="保安队长",
                    phone="13800138001",
                    department="安保部",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="李主任",
                    role="学生处主任",
                    phone="13800138002",
                    department="学生处",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="派出所",
                    role="辖区派出所",
                    phone="110",
                    is_on_call=True
                )
            ],
            is_enabled=True
        ))
        
        procedures.append(EmergencyProcedure(
            procedure_id=self._generate_procedure_id(),
            name="违规攀爬事件应急预案",
            risk_level=RiskLevel.MEDIUM,
            behavior_types=["climbing"],
            steps=[
                {"step_number": 1, "action": "立即通过广播警告", "duration_minutes": 1, "status": "pending"},
                {"step_number": 2, "action": "通知安保人员前往制止", "duration_minutes": 2, "status": "pending"},
                {"step_number": 3, "action": "准备救援设备", "duration_minutes": 3, "status": "pending"},
                {"step_number": 4, "action": "通知医护人员待命", "duration_minutes": 2, "status": "pending"},
                {"step_number": 5, "action": "事后进行安全教育", "duration_minutes": 10, "status": "pending"}
            ],
            contacts=[
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="张保安",
                    role="保安队长",
                    phone="13800138001",
                    department="安保部",
                    is_on_call=True
                ),
                EmergencyContact(
                    contact_id=self._generate_contact_id(),
                    name="王医生",
                    role="校医",
                    phone="13800138003",
                    department="医务室",
                    is_on_call=True
                )
            ],
            is_enabled=True
        ))
        
        return procedures
    
    async def get_procedures(self, risk_level: Optional[RiskLevel] = None, is_enabled: Optional[bool] = None) -> List[EmergencyProcedure]:
        return await storage.get_emergency_procedures(risk_level=risk_level, is_enabled=is_enabled)
    
    async def get_procedure_by_id(self, procedure_id: str) -> Optional[EmergencyProcedure]:
        return await storage.get_emergency_procedure_by_id(procedure_id)
    
    async def create_procedure(self, procedure: EmergencyProcedure) -> EmergencyProcedure:
        if not procedure.procedure_id:
            procedure.procedure_id = self._generate_procedure_id()
        return await storage.save_emergency_procedure(procedure)
    
    async def update_procedure(self, procedure_id: str, updates: Dict[str, Any]) -> Optional[EmergencyProcedure]:
        return await storage.update_emergency_procedure(procedure_id, updates)
    
    async def trigger_emergency_response(
        self,
        procedure_id: str,
        alert_id: Optional[str] = None,
        operator: Optional[str] = None
    ) -> Optional[EmergencyResponse]:
        procedure = await storage.get_emergency_procedure_by_id(procedure_id)
        if not procedure or not procedure.is_enabled:
            return None
        
        response_id = self._generate_response_id()
        now = datetime.now()
        
        response = EmergencyResponse(
            response_id=response_id,
            alert_id=alert_id,
            procedure_id=procedure_id,
            procedure_name=procedure.name,
            start_time=now,
            status="in_progress",
            current_step=0,
            executed_steps=[],
            notified_contacts=[],
            operator=operator
        )
        
        self._active_responses[response_id] = response
        await storage.save_emergency_response(response)
        
        asyncio.create_task(self._execute_response_steps(response_id, procedure))
        
        return response
    
    async def _execute_response_steps(self, response_id: str, procedure: EmergencyProcedure):
        response = self._active_responses.get(response_id)
        if not response:
            return
        
        for i, step in enumerate(procedure.steps):
            response.current_step = i + 1
            
            executed_step = {
                'step_number': step.get('step_number', i + 1),
                'action': step.get('action', ''),
                'start_time': datetime.now().isoformat(),
                'status': 'completed',
                'notes': f"已执行: {step.get('action', '')}"
            }
            
            response.executed_steps.append(executed_step)
            
            for contact in procedure.contacts:
                if contact.is_on_call and contact.contact_id not in response.notified_contacts:
                    response.notified_contacts.append(contact.contact_id)
            
            await storage.update_emergency_response(response_id, {
                'current_step': response.current_step,
                'executed_steps': response.executed_steps,
                'notified_contacts': response.notified_contacts
            })
            
            self._active_responses[response_id] = response
            
            await asyncio.sleep(random.uniform(0.1, 0.5))
        
        response.status = "completed"
        response.end_time = datetime.now()
        
        await storage.update_emergency_response(response_id, {
            'status': 'completed',
            'end_time': response.end_time.isoformat()
        })
        
        if response_id in self._active_responses:
            del self._active_responses[response_id]
    
    async def trigger_by_alert(self, alert: Alert) -> Optional[EmergencyResponse]:
        if alert.risk_level.value < self._auto_trigger_risk_level:
            return None
        
        procedures = await storage.get_emergency_procedures(risk_level=alert.risk_level, is_enabled=True)
        
        matching_procedure = None
        for proc in procedures:
            if alert.behavior_type in proc.behavior_types:
                matching_procedure = proc
                break
        
        if not matching_procedure and procedures:
            matching_procedure = procedures[0]
        
        if not matching_procedure:
            return None
        
        return await self.trigger_emergency_response(
            procedure_id=matching_procedure.procedure_id,
            alert_id=alert.alert_id,
            operator="自动触发"
        )
    
    async def get_active_responses(self) -> List[EmergencyResponse]:
        responses = list(self._active_responses.values())
        
        stored_active = await storage.get_emergency_responses(status="in_progress", limit=50)
        for stored in stored_active:
            if stored.response_id not in self._active_responses:
                responses.append(stored)
        
        return responses
    
    async def get_response_history(self, status: Optional[str] = None, limit: int = 50) -> List[EmergencyResponse]:
        return await storage.get_emergency_responses(status=status, limit=limit)
    
    async def get_response_by_id(self, response_id: str) -> Optional[EmergencyResponse]:
        return self._active_responses.get(response_id) or await storage.get_emergency_response_by_id(response_id)
    
    async def update_response_status(self, response_id: str, status: str, notes: Optional[str] = None) -> Optional[EmergencyResponse]:
        updates = {'status': status}
        if notes:
            updates['notes'] = notes
        if status in ['completed', 'cancelled']:
            updates['end_time'] = datetime.now().isoformat()
        
        response = await storage.update_emergency_response(response_id, updates)
        
        if response and response_id in self._active_responses:
            if status in ['completed', 'cancelled']:
                del self._active_responses[response_id]
            else:
                self._active_responses[response_id] = response
        
        return response
    
    async def add_note_to_response(self, response_id: str, note: str) -> Optional[EmergencyResponse]:
        response = await self.get_response_by_id(response_id)
        if not response:
            return None
        
        existing_notes = response.notes or ""
        new_notes = f"{existing_notes}\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {note}".strip()
        
        return await storage.update_emergency_response(response_id, {'notes': new_notes})
    
    async def get_emergency_statistics(self, days: int = 7) -> Dict[str, Any]:
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)
        
        responses = await storage.get_emergency_responses(limit=1000)
        
        in_time_range = [r for r in responses if r.start_time >= start_time]
        
        by_status = defaultdict(int)
        by_procedure = defaultdict(int)
        avg_duration = 0
        
        for r in in_time_range:
            by_status[r.status] += 1
            by_procedure[r.procedure_name] += 1
        
        completed = [r for r in in_time_range if r.status == 'completed' and r.end_time]
        if completed:
            durations = [(r.end_time - r.start_time).total_seconds() for r in completed]
            avg_duration = sum(durations) / len(durations)
        
        return {
            'time_range_days': days,
            'total_responses': len(in_time_range),
            'active_responses': len(self._active_responses),
            'by_status': dict(by_status),
            'by_procedure': dict(by_procedure),
            'average_duration_seconds': round(avg_duration, 2),
            'auto_triggered': sum(1 for r in in_time_range if r.operator == '自动触发'),
            'manual_triggered': sum(1 for r in in_time_range if r.operator != '自动触发')
        }


emergency_service = EmergencyService()
