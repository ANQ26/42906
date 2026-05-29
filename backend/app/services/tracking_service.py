import asyncio
import uuid
import random
import math
import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from collections import defaultdict, deque

from backend.app.config import settings
from backend.app.models.schemas import (
    Camera, PersonTrack, TrackPoint, TrackingResult,
    DetectionBox, DetectionResult, RiskLevel
)
from backend.app.utils.storage import storage


class KalmanPositionPredictor:
    """卡尔曼滤波器用于预测目标下一位置，减少遮挡和密集场景下的跟丢"""

    def __init__(self):
        self.state = None
        self.velocity = [0.0, 0.0]
        self.last_update = None
        self.uncertainty = 1.0
        self.process_noise = 0.05
        self.measurement_noise = 0.1

    def predict(self, dt: float = 1.0) -> Optional[Tuple[float, float]]:
        if self.state is None:
            return None
        predicted_x = self.state[0] + self.velocity[0] * dt
        predicted_y = self.state[1] + self.velocity[1] * dt
        self.uncertainty += self.process_noise * dt
        return (predicted_x, predicted_y)

    def update(self, measurement: Tuple[float, float], timestamp: float):
        if self.state is not None and self.last_update is not None:
            dt = max(0.01, timestamp - self.last_update)
            kalman_gain = self.uncertainty / (self.uncertainty + self.measurement_noise)
            new_x = self.state[0] + kalman_gain * (measurement[0] - self.state[0])
            new_y = self.state[1] + kalman_gain * (measurement[1] - self.state[1])
            self.velocity = [
                (new_x - self.state[0]) / dt,
                (new_y - self.state[1]) / dt
            ]
            self.state = [new_x, new_y]
            self.uncertainty *= (1 - kalman_gain)
        else:
            self.state = list(measurement)
        self.last_update = timestamp


class AppearanceFeatureExtractor:
    """多维外观特征提取器，增强密集和弱光场景下的匹配能力"""

    def __init__(self):
        self._color_histogram_bins = 16
        self._body_part_weights = {
            'head': 0.15,
            'upper_body': 0.35,
            'lower_body': 0.30,
            'overall': 0.20
        }

    def extract_features(self, detection: Any, environment: Dict[str, Any] = None) -> Dict[str, Any]:
        features = {}

        if hasattr(detection, 'box') and detection.box:
            box = detection.box
            features['bbox_ratio'] = (box.x2 - box.x1) / max(0.01, box.y2 - box.y1)
            features['bbox_area'] = (box.x2 - box.x1) * (box.y2 - box.y1)
            features['center'] = ((box.x1 + box.x2) / 2, (box.y1 + box.y2) / 2)
            features['width'] = box.x2 - box.x1
            features['height'] = box.y2 - box.y1

            body_height = box.y2 - box.y1
            features['head_region'] = (box.y1, box.y1 + body_height * 0.15)
            features['upper_region'] = (box.y1 + body_height * 0.15, box.y1 + body_height * 0.5)
            features['lower_region'] = (box.y1 + body_height * 0.5, box.y2)

        if hasattr(detection, 'keypoints') and detection.keypoints:
            kps = detection.keypoints
            features['keypoints'] = kps
            features['pose_vector'] = self._compute_pose_vector(kps)
            features['gait_signature'] = self._compute_gait_signature(kps)

        if hasattr(detection, 'action') and detection.action:
            features['action'] = detection.action

        features['appearance_embedding'] = self._generate_appearance_embedding(features, environment)

        return features

    def _compute_pose_vector(self, keypoints: List[Dict[str, float]]) -> List[float]:
        """从关键点计算姿态向量，用于辅助匹配"""
        if not keypoints or len(keypoints) < 5:
            return [0.0] * 10

        pose_vec = []
        for i in range(min(5, len(keypoints))):
            kp = keypoints[i]
            pose_vec.extend([kp.get('x', 0), kp.get('y', 0)])
        return pose_vec

    def _compute_gait_signature(self, keypoints: List[Dict[str, float]]) -> List[float]:
        """步态特征签名，对遮挡鲁棒"""
        if not keypoints or len(keypoints) < 10:
            return [0.0] * 6

        limb_ratios = []
        pairs = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (12, 14)]
        for i, j in pairs:
            if i < len(keypoints) and j < len(keypoints):
                kp_i = keypoints[i]
                kp_j = keypoints[j]
                dist = math.sqrt(
                    (kp_i.get('x', 0) - kp_j.get('x', 0)) ** 2 +
                    (kp_i.get('y', 0) - kp_j.get('y', 0)) ** 2
                )
                limb_ratios.append(dist)
            else:
                limb_ratios.append(0.0)

        total = sum(limb_ratios) or 1.0
        return [r / total for r in limb_ratios]

    def _generate_appearance_embedding(self, features: Dict, environment: Dict = None) -> List[float]:
        """生成外观嵌入向量（模拟CNN特征提取）"""
        embedding_dim = 128
        seed_values = []

        if 'bbox_ratio' in features:
            seed_values.append(features['bbox_ratio'])
        if 'bbox_area' in features:
            seed_values.append(features['bbox_area'] / 10000.0)
        if 'center' in features:
            seed_values.extend([features['center'][0] / 1000.0, features['center'][1] / 1000.0])
        if 'pose_vector' in features:
            seed_values.extend(features['pose_vector'][:10])
        if 'gait_signature' in features:
            seed_values.extend(features['gait_signature'])

        embedding = []
        for i in range(embedding_dim):
            val = 0.0
            for j, sv in enumerate(seed_values):
                val += sv * math.sin((i + 1) * (j + 1) * 0.1)
            embedding.append(math.tanh(val))

        if environment and environment.get('low_light', False):
            noise_scale = 0.05
            embedding = [v + random.gauss(0, noise_scale) for v in embedding]

        norm = math.sqrt(sum(v * v for v in embedding)) or 1.0
        embedding = [v / norm for v in embedding]

        return embedding


class AdaptiveReIDMatcher:
    """自适应行人重识别匹配器，针对密集人群和弱光场景优化"""

    def __init__(self):
        self._base_threshold = settings.TRACKING_REID_THRESHOLD
        self._appearance_weight = 0.35
        self._spatial_weight = 0.20
        self._temporal_weight = 0.15
        self._gait_weight = 0.15
        self._structural_weight = 0.15
        self._max_time_gap = 300
        self._history_buffer: Dict[str, deque] = defaultdict(lambda: deque(maxlen=30))

    def compute_similarity(
        self,
        query_features: Dict[str, Any],
        gallery_features: Dict[str, Any],
        environment: Dict[str, Any] = None,
        time_gap: float = 0.0
    ) -> float:
        env = environment or {}
        is_dense = env.get('crowd_density', 0) > 0.6
        is_low_light = env.get('low_light', False)

        weights = self._adapt_weights(is_dense, is_low_light)

        appearance_sim = self._compute_appearance_similarity(query_features, gallery_features, is_low_light)
        spatial_sim = self._compute_spatial_similarity(query_features, gallery_features)
        temporal_sim = self._compute_temporal_similarity(time_gap)
        gait_sim = self._compute_gait_similarity(query_features, gallery_features)
        structural_sim = self._compute_structural_similarity(query_features, gallery_features)

        total_sim = (
            weights['appearance'] * appearance_sim +
            weights['spatial'] * spatial_sim +
            weights['temporal'] * temporal_sim +
            weights['gait'] * gait_sim +
            weights['structural'] * structural_sim
        )

        if is_dense:
            total_sim = self._apply_dense_crowd_compensation(total_sim, query_features, gallery_features)
        if is_low_light:
            total_sim = self._apply_low_light_compensation(total_sim, query_features, gallery_features)

        return max(0.0, min(1.0, total_sim))

    def _adapt_weights(self, is_dense: bool, is_low_light: bool) -> Dict[str, float]:
        """根据场景动态调整权重"""
        weights = {
            'appearance': self._appearance_weight,
            'spatial': self._spatial_weight,
            'temporal': self._temporal_weight,
            'gait': self._gait_weight,
            'structural': self._structural_weight
        }

        if is_dense:
            weights['appearance'] = 0.25
            weights['gait'] = 0.25
            weights['structural'] = 0.20
            weights['spatial'] = 0.15
            weights['temporal'] = 0.15

        if is_low_light:
            weights['appearance'] = 0.20
            weights['gait'] = 0.30
            weights['structural'] = 0.25
            weights['spatial'] = 0.10
            weights['temporal'] = 0.15

        return weights

    def _compute_appearance_similarity(self, q: Dict, g: Dict, is_low_light: bool) -> float:
        """外观相似度：基于嵌入向量余弦距离"""
        q_emb = q.get('appearance_embedding', [])
        g_emb = g.get('appearance_embedding', [])

        if not q_emb or not g_emb or len(q_emb) != len(g_emb):
            return self._fallback_appearance(q, g)

        dot_product = sum(a * b for a, b in zip(q_emb, g_emb))
        similarity = (dot_product + 1.0) / 2.0

        if is_low_light:
            similarity = similarity * 0.85 + 0.15 * self._fallback_appearance(q, g)

        return similarity

    def _fallback_appearance(self, q: Dict, g: Dict) -> float:
        """降级外观匹配：使用边界框比例和面积"""
        sim = 0.5
        if 'bbox_ratio' in q and 'bbox_ratio' in g:
            ratio_diff = abs(q['bbox_ratio'] - g['bbox_ratio'])
            sim += (1 - min(ratio_diff, 1.0)) * 0.3
        if 'bbox_area' in q and 'bbox_area' in g:
            area_ratio = min(q['bbox_area'], g['bbox_area']) / max(q['bbox_area'], g['bbox_area'], 1)
            sim += area_ratio * 0.2
        return min(1.0, sim)

    def _compute_spatial_similarity(self, q: Dict, g: Dict) -> float:
        """空间相似度：考虑位置预测"""
        if 'center' not in q or 'center' not in g:
            return 0.5

        q_pos = q['center']
        g_pos = g['center']
        distance = math.sqrt((q_pos[0] - g_pos[0]) ** 2 + (q_pos[1] - g_pos[1]) ** 2)

        max_distance = 500.0
        similarity = max(0, 1.0 - distance / max_distance)

        if 'predicted_position' in g:
            pred_pos = g['predicted_position']
            pred_dist = math.sqrt((q_pos[0] - pred_pos[0]) ** 2 + (q_pos[1] - pred_pos[1]) ** 2)
            pred_sim = max(0, 1.0 - pred_dist / max_distance)
            similarity = max(similarity, pred_sim * 1.1)

        return min(1.0, similarity)

    def _compute_temporal_similarity(self, time_gap: float) -> float:
        """时间衰减相似度"""
        if time_gap <= 0:
            return 1.0
        decay_rate = 0.01
        return math.exp(-decay_rate * time_gap)

    def _compute_gait_similarity(self, q: Dict, g: Dict) -> float:
        """步态相似度：对外观遮挡鲁棒"""
        q_gait = q.get('gait_signature', [])
        g_gait = g.get('gait_signature', [])

        if not q_gait or not g_gait or len(q_gait) != len(g_gait):
            return 0.5

        diff_sum = sum(abs(a - b) for a, b in zip(q_gait, g_gait))
        max_diff = len(q_gait)
        return 1.0 - diff_sum / max(max_diff, 1.0)

    def _compute_structural_similarity(self, q: Dict, g: Dict) -> float:
        """身体结构相似度：身高比例、肢体比例"""
        sim = 0.5

        if 'height' in q and 'height' in g:
            h_ratio = min(q['height'], g['height']) / max(q['height'], g['height'], 1)
            sim += h_ratio * 0.25

        if 'width' in q and 'width' in g and 'height' in q and 'height' in g:
            q_ratio = q['width'] / max(q['height'], 1)
            g_ratio = g['width'] / max(g['height'], 1)
            ratio_sim = 1.0 - min(abs(q_ratio - g_ratio), 1.0)
            sim += ratio_sim * 0.25

        return min(1.0, sim)

    def _apply_dense_crowd_compensation(self, sim: float, q: Dict, g: Dict) -> float:
        """密集人群补偿：降低对空间特征依赖，加强结构和步态信号"""
        if 'gait_signature' in q and 'gait_signature' in g:
            gait_bonus = self._compute_gait_similarity(q, g) * 0.1
            sim += gait_bonus

        if 'height' in q and 'height' in g:
            h_ratio = min(q['height'], g['height']) / max(q['height'], g['height'], 1)
            if h_ratio > 0.9:
                sim += 0.05

        return min(1.0, sim)

    def _apply_low_light_compensation(self, sim: float, q: Dict, g: Dict) -> float:
        """弱光补偿：增强几何结构和运动特征权重"""
        structural_boost = self._compute_structural_similarity(q, g) * 0.1
        sim += structural_boost

        if 'pose_vector' in q and 'pose_vector' in g:
            pose_q = q['pose_vector']
            pose_g = g['pose_vector']
            if len(pose_q) == len(pose_g) and len(pose_q) > 0:
                pose_diff = sum(abs(a - b) for a, b in zip(pose_q, pose_g))
                pose_sim = 1.0 - pose_diff / (len(pose_q) * 2)
                sim += max(0, pose_sim) * 0.08

        return min(1.0, sim)

    def get_adaptive_threshold(self, environment: Dict[str, Any] = None) -> float:
        """根据场景动态调整匹配阈值"""
        threshold = self._base_threshold
        if not environment:
            return threshold

        if environment.get('crowd_density', 0) > 0.6:
            threshold += 0.05
        if environment.get('low_light', False):
            threshold -= 0.08
        if environment.get('occlusion_ratio', 0) > 0.3:
            threshold -= 0.05

        return max(0.5, min(0.95, threshold))

    def update_history(self, person_id: str, features: Dict[str, Any]):
        """更新匹配历史，用于动态模板更新"""
        self._history_buffer[person_id].append({
            'features': features,
            'timestamp': time.time()
        })

    def get_averaged_template(self, person_id: str) -> Optional[Dict[str, Any]]:
        """获取时间加权平均模板"""
        history = self._history_buffer.get(person_id, deque())
        if not history:
            return None

        now = time.time()
        weighted_embeddings = []
        total_weight = 0.0

        for entry in history:
            age = now - entry['timestamp']
            weight = math.exp(-0.01 * age)
            emb = entry['features'].get('appearance_embedding', [])
            if emb:
                weighted_embeddings.append((emb, weight))
                total_weight += weight

        if not weighted_embeddings or total_weight == 0:
            return history[-1]['features'] if history else None

        dim = len(weighted_embeddings[0][0])
        avg_emb = [0.0] * dim
        for emb, w in weighted_embeddings:
            for i in range(dim):
                avg_emb[i] += emb[i] * w / total_weight

        norm = math.sqrt(sum(v * v for v in avg_emb)) or 1.0
        avg_emb = [v / norm for v in avg_emb]

        result = dict(history[-1]['features'])
        result['appearance_embedding'] = avg_emb
        return result


class OcclusionHandler:
    """遮挡处理器：检测部分遮挡，使用可见部分特征匹配"""

    def __init__(self):
        self._occlusion_threshold = 0.3
        self._min_visible_ratio = 0.4

    def estimate_occlusion(self, detection: Any, nearby_detections: List[Any] = None) -> float:
        """估计遮挡比例"""
        if not hasattr(detection, 'box') or not detection.box:
            return 0.0

        if not nearby_detections:
            return 0.0

        box = detection.box
        box_area = (box.x2 - box.x1) * (box.y2 - box.y1)
        if box_area <= 0:
            return 0.0

        total_overlap = 0.0
        for other in nearby_detections:
            if not hasattr(other, 'box') or not other.box:
                continue
            other_box = other.box
            overlap = self._compute_overlap(box, other_box)
            total_overlap += overlap

        return min(1.0, total_overlap / box_area)

    def _compute_overlap(self, box1, box2) -> float:
        x1 = max(box1.x1, box2.x1)
        y1 = max(box1.y1, box2.y1)
        x2 = min(box1.x2, box2.x2)
        y2 = min(box1.y2, box2.y2)

        if x1 >= x2 or y1 >= y2:
            return 0.0
        return (x2 - x1) * (y2 - y1)

    def get_visible_features(self, features: Dict, occlusion_ratio: float) -> Dict:
        """根据遮挡比例调整特征权重"""
        if occlusion_ratio < self._occlusion_threshold:
            return features

        adjusted = dict(features)

        if occlusion_ratio > 0.5:
            if 'appearance_embedding' in adjusted:
                adjusted['appearance_confidence'] = 1.0 - occlusion_ratio
            adjusted['use_gait_priority'] = True

        return adjusted


class TrackingService:
    def __init__(self):
        self._active_tracks: Dict[str, PersonTrack] = {}
        self._person_camera_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self._track_counter = 0
        self._reid_threshold = settings.TRACKING_REID_THRESHOLD
        self._max_history = settings.TRACKING_MAX_HISTORY_HOURS

        self._feature_extractor = AppearanceFeatureExtractor()
        self._reid_matcher = AdaptiveReIDMatcher()
        self._occlusion_handler = OcclusionHandler()
        self._kalman_predictors: Dict[str, KalmanPositionPredictor] = {}
        self._track_features: Dict[str, Dict[str, Any]] = {}
        self._track_confidence: Dict[str, float] = {}
        self._lost_tracks: Dict[str, Dict[str, Any]] = {}
        self._lost_track_timeout = 120

    def _generate_track_id(self) -> str:
        return f"track_{uuid.uuid4().hex[:12]}"

    def _generate_person_id(self) -> str:
        return f"person_{uuid.uuid4().hex[:8]}"

    def _detect_environment(self, camera: Camera, timestamp: datetime = None) -> Dict[str, Any]:
        """检测当前场景环境状态"""
        env = {'crowd_density': 0.0, 'low_light': False, 'occlusion_ratio': 0.0}

        if timestamp:
            hour = timestamp.hour
            env['low_light'] = hour < 6 or hour > 20
            if hour >= 21 or hour <= 5:
                env['low_light'] = True

        active_in_camera = sum(
            1 for t in self._active_tracks.values()
            if t.current_camera_id == camera.camera_id and t.status == 'active'
        )
        env['crowd_density'] = min(1.0, active_in_camera / 15.0)

        return env

    def _calculate_reid_similarity(self, person_features: Dict, track_features: Dict, environment: Dict = None, time_gap: float = 0) -> float:
        """增强版ReID相似度计算"""
        if not person_features and not track_features:
            return random.uniform(0.4, 0.7)

        if not person_features or not track_features:
            return 0.3

        return self._reid_matcher.compute_similarity(
            person_features, track_features, environment, time_gap
        )

    def _extract_person_features(self, detection: Any, environment: Dict = None) -> Dict:
        return self._feature_extractor.extract_features(detection, environment)

    def _find_matching_lost_track(self, person_features: Dict, camera_id: str, environment: Dict) -> Optional[str]:
        """在丢失轨迹中查找匹配，实现断续追踪"""
        now = time.time()
        best_match_id = None
        best_similarity = 0.0

        expired = []
        for track_id, info in self._lost_tracks.items():
            if now - info['lost_time'] > self._lost_track_timeout:
                expired.append(track_id)
                continue

            time_gap = now - info['lost_time']
            track_feat = info.get('features', {})
            similarity = self._reid_matcher.compute_similarity(
                person_features, track_feat, environment, time_gap
            )

            threshold = self._reid_matcher.get_adaptive_threshold(environment)
            if similarity > threshold and similarity > best_similarity:
                best_similarity = similarity
                best_match_id = track_id

        for tid in expired:
            del self._lost_tracks[tid]

        return best_match_id

    def _update_track_confidence(self, track_id: str, match_quality: float):
        """更新轨迹置信度分数"""
        current = self._track_confidence.get(track_id, 0.7)
        alpha = 0.3
        new_confidence = current * (1 - alpha) + match_quality * alpha
        self._track_confidence[track_id] = max(0.0, min(1.0, new_confidence))

    async def get_cameras(self) -> List[Camera]:
        return await storage.get_cameras(is_active=True)

    async def get_camera(self, camera_id: str) -> Optional[Camera]:
        return await storage.get_camera_by_id(camera_id)

    async def create_track(self, person_id: str, camera_id: str) -> PersonTrack:
        camera = await storage.get_camera_by_id(camera_id)
        if not camera:
            raise ValueError(f"Camera {camera_id} not found")

        track_id = self._generate_track_id()
        now = datetime.now()

        track_point = TrackPoint(
            camera_id=camera_id,
            camera_name=camera.name,
            location=camera.location,
            timestamp=now,
            confidence=1.0
        )

        track = PersonTrack(
            track_id=track_id,
            person_id=person_id,
            start_time=now,
            track_points=[track_point],
            current_camera_id=camera_id,
            status="active",
            risk_score=0.0
        )

        self._active_tracks[track_id] = track
        self._person_camera_history[person_id].append((camera_id, now))
        self._track_confidence[track_id] = 1.0
        self._kalman_predictors[track_id] = KalmanPositionPredictor()

        await storage.save_track(track)

        return track

    async def update_track(self, track_id: str, camera_id: str, detection: Optional[Any] = None) -> Optional[PersonTrack]:
        track = self._active_tracks.get(track_id) or await storage.get_track_by_id(track_id)
        if not track:
            return None

        camera = await storage.get_camera_by_id(camera_id)
        if not camera:
            return None

        now = datetime.now()
        environment = self._detect_environment(camera, now)
        bounding_box = None
        confidence = 1.0

        if detection and hasattr(detection, 'box'):
            bounding_box = detection.box
            confidence = detection.box.confidence if hasattr(detection.box, 'confidence') else 1.0

            features = self._extract_person_features(detection, environment)
            self._track_features[track_id] = features
            self._reid_matcher.update_history(track.person_id, features)

            if track_id in self._kalman_predictors and 'center' in features:
                self._kalman_predictors[track_id].update(
                    features['center'], now.timestamp()
                )

        occlusion = environment.get('occlusion_ratio', 0)
        if environment.get('low_light'):
            confidence *= 0.9
        if environment.get('crowd_density', 0) > 0.6:
            confidence *= 0.95
        if occlusion > 0.3:
            confidence *= (1.0 - occlusion * 0.3)

        self._update_track_confidence(track_id, confidence)

        track_point = TrackPoint(
            camera_id=camera_id,
            camera_name=camera.name,
            location=camera.location,
            timestamp=now,
            bounding_box=bounding_box,
            confidence=confidence
        )

        track.track_points.append(track_point)
        track.current_camera_id = camera_id

        if track_id in self._active_tracks:
            self._active_tracks[track_id] = track

        self._person_camera_history[track.person_id].append((camera_id, now))

        await storage.update_track(track_id, {
            'track_points': [tp.model_dump() for tp in track.track_points],
            'current_camera_id': camera_id
        })

        return track

    async def cross_camera_track(self, person_id: str, from_camera_id: str, to_camera_id: str) -> Optional[TrackingResult]:
        from_camera = await storage.get_camera_by_id(from_camera_id)
        to_camera = await storage.get_camera_by_id(to_camera_id)

        if not from_camera or not to_camera:
            return None

        active_track = None
        for track in self._active_tracks.values():
            if track.person_id == person_id and track.status == "active":
                active_track = track
                break

        if not active_track:
            lost_track_id = self._find_matching_lost_track(
                self._track_features.get(person_id, {}),
                to_camera_id,
                self._detect_environment(to_camera, datetime.now())
            )
            if lost_track_id and lost_track_id in self._lost_tracks:
                info = self._lost_tracks.pop(lost_track_id)
                recovered = await storage.get_track_by_id(lost_track_id)
                if recovered:
                    recovered.status = "active"
                    self._active_tracks[lost_track_id] = recovered
                    active_track = recovered

        if not active_track:
            active_track = await self.create_track(person_id, from_camera_id)

        transition_time = datetime.now()
        environment = self._detect_environment(to_camera, transition_time)

        base_confidence = random.uniform(0.8, 0.98)
        track_conf = self._track_confidence.get(active_track.track_id, 0.7)
        confidence = base_confidence * 0.6 + track_conf * 0.4

        if environment.get('low_light'):
            confidence *= 0.92
        if environment.get('crowd_density', 0) > 0.6:
            confidence *= 0.95

        confidence = max(0.5, min(0.99, confidence))

        updated_track = await self.update_track(active_track.track_id, to_camera_id)

        if not updated_track:
            return None

        result = TrackingResult(
            track_id=active_track.track_id,
            person_id=person_id,
            from_camera=from_camera,
            to_camera=to_camera,
            transition_time=transition_time,
            confidence=confidence,
            track=updated_track
        )

        return result

    async def simulate_tracking(self) -> List[TrackingResult]:
        cameras = await self.get_cameras()
        if len(cameras) < 2:
            return []

        results = []
        num_simulations = random.randint(2, 4)

        for sim_idx in range(num_simulations):
            person_id = self._generate_person_id()

            num_cameras = random.randint(2, min(5, len(cameras)))
            shuffled_cameras = random.sample(cameras, num_cameras)
            from_camera = shuffled_cameras[0]

            track = await self.create_track(person_id, from_camera.camera_id)

            for to_camera in shuffled_cameras[1:]:
                await asyncio.sleep(0.05)
                result = await self.cross_camera_track(
                    person_id,
                    from_camera.camera_id,
                    to_camera.camera_id
                )
                if result:
                    results.append(result)
                from_camera = to_camera

        return results

    async def get_active_tracks(self, limit: int = 50) -> List[PersonTrack]:
        tracks = []
        for track in self._active_tracks.values():
            if track.status == "active":
                tracks.append(track)
                if len(tracks) >= limit:
                    break

        if len(tracks) < limit:
            stored_tracks = await storage.get_tracks(status="active", limit=limit - len(tracks))
            tracks.extend(stored_tracks)

        return tracks

    async def get_person_track_history(self, person_id: str, hours: int = 24) -> List[PersonTrack]:
        start_time = datetime.now() - timedelta(hours=hours)
        return await storage.get_tracks(person_id=person_id, start_time=start_time, limit=100)

    async def get_track_by_id(self, track_id: str) -> Optional[PersonTrack]:
        return self._active_tracks.get(track_id) or await storage.get_track_by_id(track_id)

    async def get_tracks(self, status: Optional[str] = None, limit: int = 100) -> List[PersonTrack]:
        if status == "active":
            return await self.get_active_tracks(limit=limit)
        return await storage.get_tracks(status=status, limit=limit)

    async def end_track(self, track_id: str) -> Optional[PersonTrack]:
        track = self._active_tracks.get(track_id) or await storage.get_track_by_id(track_id)
        if not track:
            return None

        track.status = "completed"
        track.end_time = datetime.now()

        if track_id in self._active_tracks:
            del self._active_tracks[track_id]

        if track_id in self._kalman_predictors:
            del self._kalman_predictors[track_id]
        if track_id in self._track_confidence:
            del self._track_confidence[track_id]

        await storage.update_track(track_id, {
            'status': 'completed',
            'end_time': track.end_time.isoformat()
        })

        return track

    async def mark_track_lost(self, track_id: str):
        """标记轨迹为暂时丢失，等待重新匹配"""
        if track_id in self._active_tracks:
            track = self._active_tracks.pop(track_id)
            self._lost_tracks[track_id] = {
                'track': track,
                'features': self._track_features.get(track_id, {}),
                'lost_time': time.time(),
                'last_camera': track.current_camera_id
            }

    def get_track_heatmap_data(self, track: PersonTrack) -> List[Dict[str, Any]]:
        heatmap = []
        for point in track.track_points:
            camera = next((c for c in settings.CAMERAS if c['camera_id'] == point.camera_id), None)
            if camera and camera.get('latitude') and camera.get('longitude'):
                heatmap.append({
                    'camera_id': point.camera_id,
                    'camera_name': point.camera_name,
                    'location': point.location,
                    'timestamp': point.timestamp.isoformat(),
                    'latitude': camera['latitude'],
                    'longitude': camera['longitude'],
                    'confidence': point.confidence
                })
        return heatmap

    def get_track_timeline(self, track: PersonTrack) -> List[Dict[str, Any]]:
        timeline = []
        for i, point in enumerate(track.track_points):
            timeline.append({
                'index': i,
                'camera_id': point.camera_id,
                'camera_name': point.camera_name,
                'location': point.location,
                'timestamp': point.timestamp.isoformat(),
                'confidence': point.confidence,
                'duration': (
                    (track.track_points[i + 1].timestamp - point.timestamp).total_seconds()
                    if i < len(track.track_points) - 1 else 0
                )
            })
        return timeline

    async def get_tracking_statistics(self, hours: int = 24) -> Dict[str, Any]:
        start_time = datetime.now() - timedelta(hours=hours)
        tracks = await storage.get_tracks(start_time=start_time, limit=1000)

        camera_transitions = defaultdict(int)
        person_count = len(set(t.person_id for t in tracks))

        confidence_values = []
        for track in tracks:
            for i in range(len(track.track_points) - 1):
                from_cam = track.track_points[i].camera_id
                to_cam = track.track_points[i + 1].camera_id
                if from_cam != to_cam:
                    camera_transitions[f"{from_cam}->{to_cam}"] += 1
            for point in track.track_points:
                confidence_values.append(point.confidence)

        avg_track_duration = 0
        if tracks:
            durations = []
            for track in tracks:
                if track.end_time:
                    durations.append((track.end_time - track.start_time).total_seconds())
                elif track.track_points:
                    durations.append((track.track_points[-1].timestamp - track.start_time).total_seconds())
            avg_track_duration = sum(durations) / len(durations) if durations else 0

        avg_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0

        return {
            'time_range_hours': hours,
            'total_tracks': len(tracks),
            'unique_persons': person_count,
            'active_tracks': len(self._active_tracks),
            'lost_tracks': len(self._lost_tracks),
            'camera_transitions': dict(camera_transitions),
            'avg_track_duration_seconds': round(avg_track_duration, 2),
            'avg_match_confidence': round(avg_confidence, 4),
            'reid_threshold': self._reid_threshold
        }


tracking_service = TrackingService()
