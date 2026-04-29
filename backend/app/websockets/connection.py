import asyncio
import json
from typing import Set
from fastapi import WebSocket
from datetime import datetime
from backend.app.services.detection_service import detection_service
from backend.app.services.alert_service import alert_service
from backend.app.services.llm_service import llm_service


class WebSocketManager:
    def __init__(self):
        self._active_connections: Set[WebSocket] = set()
        self._detection_tasks: dict = {}
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._active_connections.add(websocket)
        alert_service.register_websocket(websocket)
    
    async def disconnect(self, websocket: WebSocket):
        self._active_connections.discard(websocket)
        alert_service.unregister_websocket(websocket)
        
        if id(websocket) in self._detection_tasks:
            self._detection_tasks[id(websocket)].cancel()
            del self._detection_tasks[id(websocket)]
    
    async def broadcast(self, message: dict):
        disconnected = set()
        for connection in self._active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)
        
        for conn in disconnected:
            await self.disconnect(conn)
    
    async def start_detection_stream(self, websocket: WebSocket):
        task_id = id(websocket)
        
        if task_id in self._detection_tasks:
            return
        
        async def detection_loop():
            try:
                while True:
                    result = await detection_service.detect_frame()
                    
                    message = {
                        "type": "detection_result",
                        "data": result.model_dump(mode="json"),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    await websocket.send_json(message)
                    
                    if result.has_abnormal:
                        for behavior in result.abnormal_behaviors:
                            alert = await alert_service.create_alert(behavior)
                            if alert:
                                alert_message = {
                                    "type": "new_alert",
                                    "data": alert.model_dump(mode="json"),
                                    "timestamp": datetime.now().isoformat()
                                }
                                await websocket.send_json(alert_message)
                    
                    await asyncio.sleep(1.0 / 5)
                    
            except asyncio.CancelledError:
                pass
            except Exception:
                pass
        
        task = asyncio.create_task(detection_loop())
        self._detection_tasks[task_id] = task
    
    async def stop_detection_stream(self, websocket: WebSocket):
        task_id = id(websocket)
        if task_id in self._detection_tasks:
            self._detection_tasks[task_id].cancel()
            del self._detection_tasks[task_id]
    
    async def handle_message(self, websocket: WebSocket, data: str):
        try:
            message = json.loads(data)
            msg_type = message.get("type")
            
            if msg_type == "start_detection":
                await self.start_detection_stream(websocket)
                await websocket.send_json({
                    "type": "detection_started",
                    "timestamp": datetime.now().isoformat()
                })
            
            elif msg_type == "stop_detection":
                await self.stop_detection_stream(websocket)
                await websocket.send_json({
                    "type": "detection_stopped",
                    "timestamp": datetime.now().isoformat()
                })
            
            elif msg_type == "acknowledge_alert":
                alert_id = message.get("alert_id")
                if alert_id:
                    from backend.app.utils.storage import storage
                    await storage.update_alert(
                        alert_id,
                        {
                            "is_acknowledged": True,
                            "acknowledged_at": datetime.now().isoformat()
                        }
                    )
                    await websocket.send_json({
                        "type": "alert_acknowledged",
                        "alert_id": alert_id,
                        "timestamp": datetime.now().isoformat()
                    })
            
        except json.JSONDecodeError:
            pass


websocket_manager = WebSocketManager()
