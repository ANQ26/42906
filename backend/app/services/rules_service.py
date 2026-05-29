import asyncio
import uuid
import operator
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Callable
from collections import defaultdict

from backend.app.config import settings
from backend.app.models.schemas import (
    BehaviorRule, BehaviorRuleCondition, BehaviorRuleAction,
    RuleEvaluationResult, DetectionResult, Alert, RiskLevel
)
from backend.app.utils.storage import storage


class RuleEngine:
    def __init__(self):
        self._operators: Dict[str, Callable] = {
            'gt': operator.gt,
            'lt': operator.lt,
            'gte': operator.ge,
            'lte': operator.le,
            'eq': operator.eq,
            'neq': operator.ne,
            'contains': lambda a, b: str(b).lower() in str(a).lower(),
            'not_contains': lambda a, b: str(b).lower() not in str(a).lower(),
            'in': lambda a, b: a in b,
            'not_in': lambda a, b: a not in b,
            'starts_with': lambda a, b: str(a).startswith(str(b)),
            'ends_with': lambda a, b: str(a).endswith(str(b))
        }
        self._field_extractors: Dict[str, Callable] = {
            'person_count': self._extract_person_count,
            'risk_level': self._extract_risk_level,
            'behavior_type': self._extract_behavior_type,
            'confidence': self._extract_confidence,
            'location': self._extract_location,
            'time_of_day': self._extract_time_of_day,
            'involved_persons': self._extract_involved_persons,
            'has_abnormal': self._extract_has_abnormal
        }
    
    def _extract_person_count(self, data: Any) -> int:
        if isinstance(data, DetectionResult):
            return len(data.persons)
        if isinstance(data, dict):
            return len(data.get('persons', []))
        return 0
    
    def _extract_risk_level(self, data: Any) -> int:
        if isinstance(data, DetectionResult) and data.abnormal_behaviors:
            return max(b.risk_level.value for b in data.abnormal_behaviors)
        if isinstance(data, Alert):
            return data.risk_level.value
        if isinstance(data, dict):
            behaviors = data.get('abnormal_behaviors', [])
            if behaviors:
                return max(b.get('risk_level', 0) for b in behaviors)
        return 0
    
    def _extract_behavior_type(self, data: Any) -> Optional[str]:
        if isinstance(data, DetectionResult) and data.abnormal_behaviors:
            return data.abnormal_behaviors[0].behavior_id
        if isinstance(data, Alert):
            return data.behavior_type
        if isinstance(data, dict):
            behaviors = data.get('abnormal_behaviors', [])
            if behaviors:
                return behaviors[0].get('behavior_id')
            return data.get('behavior_type')
        return None
    
    def _extract_confidence(self, data: Any) -> float:
        if isinstance(data, DetectionResult) and data.abnormal_behaviors:
            return max(b.confidence for b in data.abnormal_behaviors)
        if isinstance(data, Alert):
            return data.confidence
        if isinstance(data, dict):
            behaviors = data.get('abnormal_behaviors', [])
            if behaviors:
                return max(b.get('confidence', 0) for b in behaviors)
            return data.get('confidence', 0)
        return 0
    
    def _extract_location(self, data: Any) -> Optional[str]:
        if isinstance(data, DetectionResult) and data.abnormal_behaviors:
            return data.abnormal_behaviors[0].location
        if isinstance(data, Alert):
            return data.location
        if isinstance(data, dict):
            behaviors = data.get('abnormal_behaviors', [])
            if behaviors:
                return behaviors[0].get('location')
            return data.get('location')
        return None
    
    def _extract_time_of_day(self, data: Any) -> int:
        if isinstance(data, DetectionResult):
            return data.timestamp.hour
        if isinstance(data, Alert):
            return data.timestamp.hour
        if isinstance(data, dict):
            ts = data.get('timestamp')
            if isinstance(ts, str):
                return datetime.fromisoformat(ts).hour
            if isinstance(ts, datetime):
                return ts.hour
        return datetime.now().hour
    
    def _extract_involved_persons(self, data: Any) -> int:
        if isinstance(data, DetectionResult) and data.abnormal_behaviors:
            return max(len(b.involved_persons) for b in data.abnormal_behaviors)
        if isinstance(data, dict):
            behaviors = data.get('abnormal_behaviors', [])
            if behaviors:
                return max(len(b.get('involved_persons', [])) for b in behaviors)
        return 0
    
    def _extract_has_abnormal(self, data: Any) -> bool:
        if isinstance(data, DetectionResult):
            return data.has_abnormal
        if isinstance(data, dict):
            return data.get('has_abnormal', False)
        return False
    
    def get_field_value(self, data: Any, field_name: str) -> Any:
        extractor = self._field_extractors.get(field_name)
        if extractor:
            return extractor(data)
        if isinstance(data, dict):
            return data.get(field_name)
        if hasattr(data, field_name):
            return getattr(data, field_name)
        return None
    
    def evaluate_condition(self, condition: BehaviorRuleCondition, data: Any) -> bool:
        field_value = self.get_field_value(data, condition.field)
        if field_value is None:
            return False
        
        op = self._operators.get(condition.operator)
        if not op:
            return False
        
        try:
            return op(field_value, condition.value)
        except (TypeError, ValueError):
            return False
    
    def evaluate_rule(self, rule: BehaviorRule, data: Any) -> RuleEvaluationResult:
        if not rule.is_enabled:
            return RuleEvaluationResult(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                is_triggered=False,
                matched_conditions=[],
                triggered_actions=[],
                evaluation_time=datetime.now()
            )
        
        matched_conditions = []
        for i, condition in enumerate(rule.conditions):
            if self.evaluate_condition(condition, data):
                matched_conditions.append(i)
        
        is_triggered = len(matched_conditions) == len(rule.conditions) if rule.conditions else False
        
        triggered_actions = rule.actions if is_triggered else []
        
        return RuleEvaluationResult(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            is_triggered=is_triggered,
            matched_conditions=matched_conditions,
            triggered_actions=triggered_actions,
            evaluation_time=datetime.now()
        )
    
    def evaluate_all_rules(self, rules: List[BehaviorRule], data: Any) -> List[RuleEvaluationResult]:
        sorted_rules = sorted(rules, key=lambda r: r.priority, reverse=True)
        return [self.evaluate_rule(rule, data) for rule in sorted_rules]


class RulesService:
    def __init__(self):
        self._rule_engine = RuleEngine()
        self._enabled = settings.RULE_ENGINE_ENABLED
        self._init_default_rules()
    
    @property
    def rule_engine(self) -> RuleEngine:
        return self._rule_engine
    
    def _generate_rule_id(self) -> str:
        return f"rule_{uuid.uuid4().hex[:12]}"
    
    def _init_default_rules(self):
        self._ensure_default_rules_sync()
    
    def _ensure_default_rules_sync(self):
        try:
            import json
            with open(settings.RULES_FILE, 'r', encoding='utf-8') as f:
                rules = json.load(f)
            if not rules:
                default_rules = self._get_default_rules()
                rules_data = []
                for rule in default_rules:
                    rule_dict = rule.model_dump()
                    for key, value in rule_dict.items():
                        if isinstance(value, datetime):
                            rule_dict[key] = value.isoformat()
                        elif isinstance(value, RiskLevel):
                            rule_dict[key] = value.value
                    rules_data.append(rule_dict)
                with open(settings.RULES_FILE, 'w', encoding='utf-8') as f:
                    json.dump(rules_data, f, ensure_ascii=False, indent=2)
        except (json.JSONDecodeError, FileNotFoundError):
            default_rules = self._get_default_rules()
            rules_data = []
            for rule in default_rules:
                rule_dict = rule.model_dump()
                for key, value in rule_dict.items():
                    if isinstance(value, datetime):
                        rule_dict[key] = value.isoformat()
                    elif isinstance(value, RiskLevel):
                        rule_dict[key] = value.value
                rules_data.append(rule_dict)
            with open(settings.RULES_FILE, 'w', encoding='utf-8') as f:
                json.dump(rules_data, f, ensure_ascii=False, indent=2)
    
    async def _ensure_default_rules(self):
        rules = await storage.get_rules(limit=100)
        if not rules:
            default_rules = self._get_default_rules()
            for rule in default_rules:
                await storage.save_rule(rule)
    
    def _get_default_rules(self) -> List[BehaviorRule]:
        rules = []
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="高危人群聚集检测",
            description="当检测到操场区域聚集人数超过10人时，触发高风险告警",
            behavior_type="crowd",
            risk_level=RiskLevel.HIGH,
            conditions=[
                BehaviorRuleCondition(field="person_count", operator="gt", value=10),
                BehaviorRuleCondition(field="location", operator="contains", value="操场"),
                BehaviorRuleCondition(field="has_abnormal", operator="eq", value=True)
            ],
            actions=[
                BehaviorRuleAction(action_type="alert_high_risk", parameters={"notify_security": True}),
                BehaviorRuleAction(action_type="push_notification", parameters={"urgency": "high"})
            ],
            priority=10,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="夜间异常行为检测",
            description="夜间(22:00-6:00)检测到任何异常行为时，提高风险等级",
            behavior_type="any",
            risk_level=RiskLevel.MEDIUM,
            conditions=[
                BehaviorRuleCondition(field="time_of_day", operator="gte", value=22),
                BehaviorRuleCondition(field="has_abnormal", operator="eq", value=True)
            ],
            actions=[
                BehaviorRuleAction(action_type="escalate_risk", parameters={"new_level": 3}),
                BehaviorRuleAction(action_type="notify_night_security", parameters={})
            ],
            priority=9,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="高置信度斗殴检测",
            description="当斗殴行为检测置信度超过0.8时，立即触发应急响应",
            behavior_type="fighting",
            risk_level=RiskLevel.HIGH,
            conditions=[
                BehaviorRuleCondition(field="behavior_type", operator="eq", value="fighting"),
                BehaviorRuleCondition(field="confidence", operator="gte", value=0.8),
                BehaviorRuleCondition(field="involved_persons", operator="gte", value=2)
            ],
            actions=[
                BehaviorRuleAction(action_type="trigger_emergency", parameters={"procedure": "校园暴力事件应急预案"}),
                BehaviorRuleAction(action_type="push_notification", parameters={"urgency": "critical"})
            ],
            priority=10,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="实验楼违规攀爬检测",
            description="实验楼区域检测到攀爬行为时，立即通知安保",
            behavior_type="climbing",
            risk_level=RiskLevel.MEDIUM,
            conditions=[
                BehaviorRuleCondition(field="behavior_type", operator="eq", value="climbing"),
                BehaviorRuleCondition(field="location", operator="contains", value="实验楼")
            ],
            actions=[
                BehaviorRuleAction(action_type="broadcast_warning", parameters={"location": "实验楼"}),
                BehaviorRuleAction(action_type="notify_security", parameters={"area": "实验楼"})
            ],
            priority=7,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="宿舍区异常徘徊预警",
            description="宿舍区凌晨1-5点检测到徘徊行为时，推送警告",
            behavior_type="loitering",
            risk_level=RiskLevel.LOW,
            conditions=[
                BehaviorRuleCondition(field="behavior_type", operator="eq", value="loitering"),
                BehaviorRuleCondition(field="location", operator="contains", value="宿舍"),
                BehaviorRuleCondition(field="time_of_day", operator="gte", value=1),
                BehaviorRuleCondition(field="time_of_day", operator="lte", value=5)
            ],
            actions=[
                BehaviorRuleAction(action_type="push_notification", parameters={"urgency": "medium"}),
                BehaviorRuleAction(action_type="enhanced_monitoring", parameters={"duration": 30})
            ],
            priority=6,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        rules.append(BehaviorRule(
            rule_id=self._generate_rule_id(),
            name="图书馆门口异常奔跑检测",
            description="图书馆门口检测到多人异常奔跑时，关注是否有紧急情况",
            behavior_type="running",
            risk_level=RiskLevel.LOW,
            conditions=[
                BehaviorRuleCondition(field="behavior_type", operator="eq", value="running"),
                BehaviorRuleCondition(field="location", operator="contains", value="图书馆"),
                BehaviorRuleCondition(field="person_count", operator="gte", value=2)
            ],
            actions=[
                BehaviorRuleAction(action_type="mark_for_review", parameters={}),
                BehaviorRuleAction(action_type="push_notification", parameters={"urgency": "low"})
            ],
            priority=5,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ))
        
        return rules
    
    async def get_rules(self, behavior_type: Optional[str] = None, is_enabled: Optional[bool] = None) -> List[BehaviorRule]:
        return await storage.get_rules(behavior_type=behavior_type, is_enabled=is_enabled)
    
    async def get_rule_by_id(self, rule_id: str) -> Optional[BehaviorRule]:
        return await storage.get_rule_by_id(rule_id)
    
    async def create_rule(self, rule: BehaviorRule) -> BehaviorRule:
        if not rule.rule_id:
            rule.rule_id = self._generate_rule_id()
        rule.created_at = datetime.now()
        rule.updated_at = datetime.now()
        return await storage.save_rule(rule)
    
    async def update_rule(self, rule_id: str, updates: Dict[str, Any]) -> Optional[BehaviorRule]:
        updates['updated_at'] = datetime.now().isoformat()
        return await storage.update_rule(rule_id, updates)
    
    async def delete_rule(self, rule_id: str) -> bool:
        return await storage.delete_rule(rule_id)
    
    async def toggle_rule(self, rule_id: str, is_enabled: bool) -> Optional[BehaviorRule]:
        return await self.update_rule(rule_id, {'is_enabled': is_enabled})
    
    async def evaluate_rules(self, data: Any) -> List[RuleEvaluationResult]:
        if not self._enabled:
            return []
        
        rules = await self.get_rules(is_enabled=True)
        return self._rule_engine.evaluate_all_rules(rules, data)
    
    async def evaluate_rule_by_id(self, rule_id: str, data: Any) -> Optional[RuleEvaluationResult]:
        rule = await self.get_rule_by_id(rule_id)
        if not rule:
            return None
        return self._rule_engine.evaluate_rule(rule, data)
    
    async def execute_actions(self, evaluation_results: List[RuleEvaluationResult], context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        executed = []
        
        for result in evaluation_results:
            if not result.is_triggered:
                continue
            
            for action in result.triggered_actions:
                action_result = await self._execute_action(action, result, context or {})
                executed.append(action_result)
        
        return executed
    
    async def _execute_action(self, action: BehaviorRuleAction, result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        action_handlers = {
            'alert_high_risk': self._action_alert_high_risk,
            'push_notification': self._action_push_notification,
            'escalate_risk': self._action_escalate_risk,
            'trigger_emergency': self._action_trigger_emergency,
            'broadcast_warning': self._action_broadcast_warning,
            'notify_security': self._action_notify_security,
            'notify_night_security': self._action_notify_night_security,
            'mark_for_review': self._action_mark_for_review,
            'enhanced_monitoring': self._action_enhanced_monitoring
        }
        
        handler = action_handlers.get(action.action_type)
        if handler:
            try:
                result_data = await handler(action.parameters, result, context)
                return {
                    'rule_id': result.rule_id,
                    'rule_name': result.rule_name,
                    'action_type': action.action_type,
                    'status': 'success',
                    'result': result_data,
                    'timestamp': datetime.now().isoformat()
                }
            except Exception as e:
                return {
                    'rule_id': result.rule_id,
                    'rule_name': result.rule_name,
                    'action_type': action.action_type,
                    'status': 'error',
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
        else:
            return {
                'rule_id': result.rule_id,
                'rule_name': result.rule_name,
                'action_type': action.action_type,
                'status': 'skipped',
                'reason': f'Unknown action type: {action.action_type}',
                'timestamp': datetime.now().isoformat()
            }
    
    async def _action_alert_high_risk(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'alert_created': True, 'risk_level': 'high', **params}
    
    async def _action_push_notification(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'pushed': True, **params}
    
    async def _action_escalate_risk(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'risk_escalated': True, 'new_level': params.get('new_level'), **params}
    
    async def _action_trigger_emergency(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'emergency_triggered': True, 'procedure': params.get('procedure'), **params}
    
    async def _action_broadcast_warning(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'broadcast_sent': True, **params}
    
    async def _action_notify_security(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'security_notified': True, **params}
    
    async def _action_notify_night_security(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'night_security_notified': True, **params}
    
    async def _action_mark_for_review(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'marked_for_review': True, **params}
    
    async def _action_enhanced_monitoring(self, params: Dict[str, Any], result: RuleEvaluationResult, context: Dict[str, Any]) -> Dict[str, Any]:
        return {'enhanced_monitoring_enabled': True, **params}
    
    async def get_rule_statistics(self, days: int = 7) -> Dict[str, Any]:
        rules = await self.get_rules()
        enabled_rules = [r for r in rules if r.is_enabled]
        
        by_risk = defaultdict(int)
        by_behavior = defaultdict(int)
        by_priority = defaultdict(int)
        
        for rule in rules:
            by_risk[rule.risk_level.name] += 1
            by_behavior[rule.behavior_type] += 1
            by_priority[rule.priority] += 1
        
        return {
            'time_range_days': days,
            'total_rules': len(rules),
            'enabled_rules': len(enabled_rules),
            'disabled_rules': len(rules) - len(enabled_rules),
            'by_risk_level': dict(by_risk),
            'by_behavior_type': dict(by_behavior),
            'by_priority': dict(sorted(by_priority.items())),
            'avg_conditions_per_rule': sum(len(r.conditions) for r in rules) / max(1, len(rules)),
            'avg_actions_per_rule': sum(len(r.actions) for r in rules) / max(1, len(rules))
        }


rules_service = RulesService()
