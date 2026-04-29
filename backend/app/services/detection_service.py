import asyncio
import random
import uuid
from typing import List, Optional
from datetime import datetime
from backend.app.config import settings
from backend.app.models.schemas import (
    DetectionResult,
    PersonDetection,
    AbnormalBehavior,
    DetectionBox,
    RiskLevel
)


class DetectionService:
    def __init__(self):
        self._frame_counter = 0
        self._last_abnormal_time: Optional[datetime] = None
        self._abnormal_patterns = {
            "fighting": {"weight": 0.05, "min_persons": 2},
            "climbing": {"weight": 0.03, "min_persons": 1},
            "weapon": {"weight": 0.02, "min_persons": 1},
            "running": {"weight": 0.08, "min_persons": 1},
            "loitering": {"weight": 0.06, "min_persons": 1},
            "crowd": {"weight": 0.04, "min_persons": 5},
        }
        self._action_types = ["walking", "standing", "sitting", "running", "gesturing"]
        self._locations = ["教学楼入口", "操场", "宿舍楼下", "图书馆门口", "食堂门口", "实验楼走廊"]
    
    def _generate_person_id(self) -> str:
        return f"person_{uuid.uuid4().hex[:8]}"
    
    def _generate_box(self, frame_width: int = 640, frame_height: int = 480) -> DetectionBox:
        width = random.randint(50, 150)
        height = random.randint(100, 250)
        x1 = random.randint(0, frame_width - width)
        y1 = random.randint(0, frame_height - height)
        
        return DetectionBox(
            x1=float(x1),
            y1=float(y1),
            x2=float(x1 + width),
            y2=float(y1 + height),
            confidence=round(random.uniform(0.7, 0.98), 2),
            class_name="person"
        )
    
    def _generate_keypoints(self) -> List[dict]:
        keypoint_names = [
            "nose", "left_eye", "right_eye", "left_ear", "right_ear",
            "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
            "left_wrist", "right_wrist", "left_hip", "right_hip",
            "left_knee", "right_knee", "left_ankle", "right_ankle"
        ]
        
        return [
            {
                "name": name,
                "x": round(random.uniform(0, 1), 2),
                "y": round(random.uniform(0, 1), 2),
                "confidence": round(random.uniform(0.5, 0.95), 2)
            }
            for name in keypoint_names
        ]
    
    def _should_generate_abnormal(self, behavior_id: str) -> bool:
        if self._last_abnormal_time:
            time_diff = (datetime.now() - self._last_abnormal_time).total_seconds()
            if time_diff < settings.ALERT_COOLDOWN_SECONDS:
                return False
        
        pattern = self._abnormal_patterns.get(behavior_id)
        if not pattern:
            return False
        
        return random.random() < pattern["weight"]
    
    def _get_behavior_info(self, behavior_id: str) -> Optional[dict]:
        for behavior in settings.ABNORMAL_BEHAVIORS:
            if behavior["id"] == behavior_id:
                return behavior
        return None
    
    async def detect_frame(self) -> DetectionResult:
        self._frame_counter += 1
        
        person_count = random.randint(1, 8)
        persons: List[PersonDetection] = []
        
        for _ in range(person_count):
            person = PersonDetection(
                person_id=self._generate_person_id(),
                box=self._generate_box(),
                keypoints=self._generate_keypoints(),
                action=random.choice(self._action_types)
            )
            persons.append(person)
        
        abnormal_behaviors: List[AbnormalBehavior] = []
        has_abnormal = False
        
        for behavior_id, pattern in self._abnormal_patterns.items():
            if person_count >= pattern["min_persons"] and self._should_generate_abnormal(behavior_id):
                behavior_info = self._get_behavior_info(behavior_id)
                if behavior_info:
                    involved_count = min(pattern["min_persons"] + random.randint(0, 2), person_count)
                    involved_persons = [p.person_id for p in persons[:involved_count]]
                    
                    abnormal = AbnormalBehavior(
                        behavior_id=behavior_id,
                        behavior_name=behavior_info["name"],
                        risk_level=RiskLevel(behavior_info["risk_level"]),
                        description=behavior_info["description"],
                        confidence=round(random.uniform(0.6, 0.95), 2),
                        involved_persons=involved_persons,
                        location=random.choice(self._locations)
                    )
                    abnormal_behaviors.append(abnormal)
                    has_abnormal = True
                    self._last_abnormal_time = datetime.now()
                    break
        
        return DetectionResult(
            frame_id=self._frame_counter,
            persons=persons,
            abnormal_behaviors=abnormal_behaviors,
            has_abnormal=has_abnormal
        )
    
    async def detect_batch(self, count: int = 10) -> List[DetectionResult]:
        results = []
        for _ in range(count):
            result = await self.detect_frame()
            results.append(result)
            await asyncio.sleep(0.05)
        return results


detection_service = DetectionService()
