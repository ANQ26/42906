import asyncio
import uuid
import random
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from collections import defaultdict

from backend.app.config import settings
from backend.app.models.schemas import (
    PushDevice, PushMessage, PushRecord, PushResult,
    Alert, RiskLevel
)
from backend.app.utils.storage import storage


class PushService:
    def __init__(self):
        self._enabled = settings.PUSH_SERVICE_ENABLED
        self._max_retries = settings.PUSH_MAX_RETRIES
        self._active_devices: Dict[str, PushDevice] = {}
        self._push_queue: asyncio.Queue = asyncio.Queue()
        self._is_processing = False
    
    def _generate_device_id(self) -> str:
        return f"device_{uuid.uuid4().hex[:12]}"
    
    def _generate_message_id(self) -> str:
        return f"msg_{uuid.uuid4().hex[:12]}"
    
    def _generate_record_id(self) -> str:
        return f"record_{uuid.uuid4().hex[:12]}"
    
    async def register_device(
        self,
        device_name: str,
        device_type: str,
        push_token: str,
        user_id: Optional[str] = None
    ) -> PushDevice:
        device = PushDevice(
            device_id=self._generate_device_id(),
            device_name=device_name,
            device_type=device_type,
            push_token=push_token,
            user_id=user_id,
            is_active=True,
            created_at=datetime.now(),
            last_used=None
        )
        
        saved_device = await storage.save_push_device(device)
        self._active_devices[saved_device.device_id] = saved_device
        
        return saved_device
    
    async def unregister_device(self, device_id: str) -> bool:
        device = await storage.update_push_device(device_id, {'is_active': False})
        if device and device_id in self._active_devices:
            del self._active_devices[device_id]
        return device is not None
    
    async def get_devices(self, is_active: Optional[bool] = None, user_id: Optional[str] = None) -> List[PushDevice]:
        return await storage.get_push_devices(is_active=is_active, user_id=user_id)
    
    async def update_device(self, device_id: str, updates: Dict[str, Any]) -> Optional[PushDevice]:
        device = await storage.update_push_device(device_id, updates)
        if device and device.is_active:
            self._active_devices[device_id] = device
        elif device_id in self._active_devices:
            del self._active_devices[device_id]
        return device
    
    async def create_message(
        self,
        title: str,
        body: str,
        alert_id: Optional[str] = None,
        risk_level: Optional[RiskLevel] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> PushMessage:
        return PushMessage(
            message_id=self._generate_message_id(),
            title=title,
            body=body,
            alert_id=alert_id,
            risk_level=risk_level,
            data=data or {},
            created_at=datetime.now()
        )
    
    def _build_alert_message(self, alert: Alert) -> Dict[str, Any]:
        risk_labels = {1: '低风险', 2: '中风险', 3: '高风险'}
        risk_label = risk_labels.get(alert.risk_level.value, '未知')
        
        title = f"【{risk_label}】{alert.behavior_name}"
        body = f"{alert.location or '校园区域'}检测到{alert.behavior_name}，置信度{int(alert.confidence * 100)}%"
        
        if alert.semantic_analysis:
            body += f"。{alert.semantic_analysis.event_summary[:50]}..."
        
        return {'title': title, 'body': body}
    
    async def push_to_alert(self, alert: Alert) -> PushResult:
        msg_data = self._build_alert_message(alert)
        message = await self.create_message(
            title=msg_data['title'],
            body=msg_data['body'],
            alert_id=alert.alert_id,
            risk_level=alert.risk_level,
            data={
                'behavior_type': alert.behavior_type,
                'location': alert.location,
                'confidence': alert.confidence,
                'timestamp': alert.timestamp.isoformat()
            }
        )
        
        return await self.push_to_all_devices(message)
    
    async def push_to_device(self, message: PushMessage, device_id: str) -> PushResult:
        if not self._enabled:
            return PushResult(success=False, sent_count=0, failed_count=1, results=[])
        
        device = await storage.update_push_device(device_id, {'last_used': datetime.now().isoformat()})
        if not device or not device.is_active:
            record = PushRecord(
                record_id=self._generate_record_id(),
                message=message,
                device_id=device_id,
                status="failed",
                error_message="Device not found or inactive",
                retry_count=0
            )
            await storage.save_push_record(record)
            return PushResult(success=False, sent_count=0, failed_count=1, results=[record])
        
        return await self._send_push(message, [device])
    
    async def push_to_devices(self, message: PushMessage, device_ids: List[str]) -> PushResult:
        if not self._enabled:
            return PushResult(success=False, sent_count=0, failed_count=len(device_ids), results=[])
        
        devices = []
        for device_id in device_ids:
            device = await storage.update_push_device(device_id, {'last_used': datetime.now().isoformat()})
            if device and device.is_active:
                devices.append(device)
        
        return await self._send_push(message, devices)
    
    async def push_to_user(self, message: PushMessage, user_id: str) -> PushResult:
        if not self._enabled:
            return PushResult(success=False, sent_count=0, failed_count=0, results=[])
        
        devices = await storage.get_push_devices(is_active=True, user_id=user_id)
        for device in devices:
            await storage.update_push_device(device.device_id, {'last_used': datetime.now().isoformat()})
        
        return await self._send_push(message, devices)
    
    async def push_to_all_devices(self, message: PushMessage) -> PushResult:
        if not self._enabled:
            return PushResult(success=False, sent_count=0, failed_count=0, results=[])
        
        devices = await storage.get_push_devices(is_active=True)
        for device in devices:
            await storage.update_push_device(device.device_id, {'last_used': datetime.now().isoformat()})
        
        return await self._send_push(message, devices)
    
    async def _send_push(self, message: PushMessage, devices: List[PushDevice]) -> PushResult:
        results = []
        sent_count = 0
        failed_count = 0
        
        for device in devices:
            record = await self._send_single_push(message, device)
            results.append(record)
            if record.status == "sent":
                sent_count += 1
            else:
                failed_count += 1
        
        return PushResult(
            success=sent_count > 0,
            sent_count=sent_count,
            failed_count=failed_count,
            results=results
        )
    
    async def _send_single_push(self, message: PushMessage, device: PushDevice) -> PushRecord:
        success = random.random() > 0.05
        now = datetime.now()
        
        if success:
            record = PushRecord(
                record_id=self._generate_record_id(),
                message=message,
                device_id=device.device_id,
                status="sent",
                sent_at=now,
                retry_count=0
            )
        else:
            record = PushRecord(
                record_id=self._generate_record_id(),
                message=message,
                device_id=device.device_id,
                status="failed",
                sent_at=now,
                error_message="模拟推送失败",
                retry_count=0
            )
        
        await storage.save_push_record(record)
        
        if not success and record.retry_count < self._max_retries:
            asyncio.create_task(self._retry_push(record, device))
        
        return record
    
    async def _retry_push(self, record: PushRecord, device: PushDevice):
        for i in range(record.retry_count, self._max_retries):
            await asyncio.sleep(random.uniform(1, 3))
            
            success = random.random() > 0.1
            if success:
                await storage.update_push_device(device.device_id, {
                    'status': 'sent',
                    'sent_at': datetime.now().isoformat(),
                    'retry_count': i + 1,
                    'error_message': None
                })
                return
        
        await storage.update_push_device(device.device_id, {
            'status': 'failed_permanently',
            'retry_count': self._max_retries
        })
    
    async def queue_push(self, message: PushMessage, device_ids: Optional[List[str]] = None):
        await self._push_queue.put({'message': message, 'device_ids': device_ids})
        
        if not self._is_processing:
            self._is_processing = True
            asyncio.create_task(self._process_queue())
    
    async def _process_queue(self):
        try:
            while not self._push_queue.empty():
                item = await self._push_queue.get()
                message = item['message']
                device_ids = item['device_ids']
                
                if device_ids:
                    await self.push_to_devices(message, device_ids)
                else:
                    await self.push_to_all_devices(message)
                
                self._push_queue.task_done()
        finally:
            self._is_processing = False
    
    async def get_push_records(self, status: Optional[str] = None, device_id: Optional[str] = None, limit: int = 100) -> List[PushRecord]:
        return await storage.get_push_records(status=status, device_id=device_id, limit=limit)
    
    async def get_push_statistics(self, days: int = 7) -> Dict[str, Any]:
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)
        
        devices = await storage.get_push_devices(limit=1000)
        records = await storage.get_push_records(limit=1000)
        
        in_time_range = [r for r in records if r.message.created_at >= start_time]
        
        by_status = defaultdict(int)
        by_risk_level = defaultdict(int)
        by_device_type = defaultdict(int)
        
        for r in in_time_range:
            by_status[r.status] += 1
            if r.message.risk_level:
                by_risk_level[r.message.risk_level.name] += 1
        
        for d in devices:
            by_device_type[d.device_type] += 1
        
        success_rate = by_status.get('sent', 0) / max(1, len(in_time_range))
        
        return {
            'time_range_days': days,
            'total_devices': len(devices),
            'active_devices': len([d for d in devices if d.is_active]),
            'total_pushes': len(in_time_range),
            'sent_pushes': by_status.get('sent', 0),
            'failed_pushes': by_status.get('failed', 0),
            'success_rate': round(success_rate, 4),
            'by_status': dict(by_status),
            'by_risk_level': dict(by_risk_level),
            'by_device_type': dict(by_device_type),
            'queue_size': self._push_queue.qsize()
        }
    
    def test_connection(self) -> Dict[str, Any]:
        return {
            'service_enabled': self._enabled,
            'max_retries': self._max_retries,
            'queue_size': self._push_queue.qsize(),
            'active_devices': len(self._active_devices),
            'timestamp': datetime.now().isoformat()
        }


push_service = PushService()
