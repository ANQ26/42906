from typing import Dict, List, Optional, Any, ClassVar
from dataclasses import dataclass, field
from backend.app.config.constants import DEFAULT_FALLBACK_BEHAVIOR, VALID_RISK_LEVELS


@dataclass
class BehaviorTemplate:
    behavior_id: str
    behavior_name: str
    risk_level: int
    description: str
    risk_description: str
    suggested_actions: List[str]
    summary_templates: List[str] = field(default_factory=list)
    min_persons: int = 1
    enabled: bool = True
    
    def __post_init__(self):
        if self.risk_level not in VALID_RISK_LEVELS:
            raise ValueError(
                f"Invalid risk_level for behavior '{self.behavior_id}': {self.risk_level}. "
                f"Must be one of {VALID_RISK_LEVELS}"
            )
        
        if not self.summary_templates:
            self.summary_templates = [
                f"在{{}}区域检测到{self.behavior_name}行为，涉及{{}}人。",
                f"监控系统识别到{{}}区域存在{self.behavior_name}，请关注。"
            ]
    
    def get_summary(self, location: str, person_count: int) -> str:
        import random
        if self.summary_templates:
            template = random.choice(self.summary_templates)
            try:
                return template.format(location, person_count)
            except (KeyError, IndexError):
                pass
        return f"在{location}区域检测到{self.behavior_name}行为，涉及{person_count}人。"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "behavior_id": self.behavior_id,
            "behavior_name": self.behavior_name,
            "risk_level": self.risk_level,
            "description": self.description,
            "risk_description": self.risk_description,
            "suggested_actions": self.suggested_actions.copy(),
            "summary_templates": self.summary_templates.copy(),
            "min_persons": self.min_persons,
            "enabled": self.enabled
        }


BEHAVIOR_TEMPLATES: Dict[str, BehaviorTemplate] = {}


def _init_behavior_templates():
    global BEHAVIOR_TEMPLATES
    
    templates = [
        BehaviorTemplate(
            behavior_id="fighting",
            behavior_name="追逐斗殴",
            risk_level=3,
            description="多人暴力冲突行为",
            risk_description="检测到多人暴力冲突行为，存在严重安全隐患，可能造成人员受伤。",
            suggested_actions=[
                "立即通知安保人员前往现场处置",
                "通过监控系统实时跟踪事态发展",
                "联系学校领导和医护人员准备",
                "保存完整监控录像作为证据"
            ],
            summary_templates=[
                "监控画面显示{}区域有{}名学生发生肢体冲突，动作剧烈，疑似斗殴行为。",
                "在{}监测到多人聚集并发生推搡、打斗动作，检测系统已自动识别为追逐斗殴行为。",
                "{}区域检测到异常激烈的肢体接触，根据动作特征判定为斗殴行为，风险等级高。"
            ],
            min_persons=2
        ),
        
        BehaviorTemplate(
            behavior_id="climbing",
            behavior_name="违规攀爬",
            risk_level=2,
            description="攀爬危险区域或设施",
            risk_description="检测到人员攀爬危险区域，可能存在坠落风险，属于违规行为。",
            suggested_actions=[
                "通过广播警告攀爬人员停止危险行为",
                "通知安保人员前往劝导和制止",
                "检查该区域安全防护设施是否完善",
                "记录事件并进行安全警示教育"
            ],
            summary_templates=[
                "在{}区域检测到有人正在攀爬围栏/墙体，属于违规攀爬行为，存在坠落危险。",
                "监控系统识别到人员在{}进行攀爬动作，该区域禁止攀爬，存在安全隐患。",
                "{}区域检测到攀爬行为，人员正在翻越障碍物，已触发违规告警。"
            ],
            min_persons=1
        ),
        
        BehaviorTemplate(
            behavior_id="weapon",
            behavior_name="危险物品携带",
            risk_level=3,
            description="携带刀具、棍棒等危险物品",
            risk_description="检测到人员携带疑似危险物品，可能对他人安全构成威胁。",
            suggested_actions=[
                "密切监控携带物品人员的动向",
                "通知安保人员携带装备前往核查",
                "提醒周围人员注意安全",
                "准备应急处置预案"
            ],
            summary_templates=[
                "在{}区域检测到人员携带疑似危险物品（刀具/棍棒），系统判定为高风险行为。",
                "监控识别到人员在{}持有可疑物品，形状特征符合危险物品类型。",
                "{}区域检测到危险物品携带行为，相关人员正在移动，请立即核查。"
            ],
            min_persons=1
        ),
        
        BehaviorTemplate(
            behavior_id="running",
            behavior_name="异常奔跑",
            risk_level=1,
            description="人员快速移动可能存在异常",
            risk_description="检测到人员异常奔跑，可能存在紧急情况或追逐行为。",
            suggested_actions=[
                "观察奔跑人员的去向和原因",
                "检查是否有其他异常情况伴随",
                "必要时通知安保人员关注",
                "记录事件以便后续分析"
            ],
            summary_templates=[
                "在{}区域检测到人员快速奔跑，行为异常，可能存在紧急情况。",
                "监控系统识别到{}区域有人以异常速度移动，疑似紧急奔跑行为。",
                "{}区域检测到异常奔跑行为，请关注是否有其他异常情况。"
            ],
            min_persons=1
        ),
        
        BehaviorTemplate(
            behavior_id="loitering",
            behavior_name="异常徘徊",
            risk_level=1,
            description="人员在敏感区域长时间逗留",
            risk_description="检测到人员在敏感区域长时间徘徊，可能存在可疑行为。",
            suggested_actions=[
                "持续监控该人员行为",
                "记录停留时间和活动范围",
                "如行为持续异常通知安保人员",
                "核查该区域近期是否有安全事件"
            ],
            summary_templates=[
                "在{}区域检测到人员长时间徘徊，已超过正常停留时间，存在可疑行为。",
                "监控系统识别到人员在{}区域逗留超过阈值，判定为异常徘徊行为。",
                "{}区域检测到可疑徘徊行为，人员在同一区域反复移动，请关注。"
            ],
            min_persons=1
        ),
        
        BehaviorTemplate(
            behavior_id="crowd",
            behavior_name="人群聚集",
            risk_level=2,
            description="大量人员聚集可能引发安全问题",
            risk_description="检测到大量人员聚集，可能引发踩踏或冲突风险。",
            suggested_actions=[
                "监控聚集人群的动向和情绪",
                "通知安保人员前往维持秩序",
                "检查疏散通道是否畅通",
                "准备人群疏导预案"
            ],
            summary_templates=[
                "在{}区域检测到大量人员聚集，人数超过预警阈值，存在安全风险。",
                "监控系统识别到{}区域人群密度过高，已触发人群聚集告警。",
                "{}区域检测到异常聚集行为，大量人员正在集结，请关注秩序情况。"
            ],
            min_persons=5
        ),
    ]
    
    BEHAVIOR_TEMPLATES = {t.behavior_id: t for t in templates}


def get_behavior_template(behavior_id: str) -> Optional[BehaviorTemplate]:
    if not BEHAVIOR_TEMPLATES:
        _init_behavior_templates()
    
    return BEHAVIOR_TEMPLATES.get(behavior_id)


def get_default_template() -> BehaviorTemplate:
    if not BEHAVIOR_TEMPLATES:
        _init_behavior_templates()
    
    default = BEHAVIOR_TEMPLATES.get(DEFAULT_FALLBACK_BEHAVIOR)
    if default:
        return default
    
    return next(iter(BEHAVIOR_TEMPLATES.values()))


def validate_behavior_type(behavior_id: str) -> bool:
    if not BEHAVIOR_TEMPLATES:
        _init_behavior_templates()
    
    if behavior_id not in BEHAVIOR_TEMPLATES:
        return False
    
    template = BEHAVIOR_TEMPLATES[behavior_id]
    return template.enabled


def get_all_enabled_behaviors() -> Dict[str, BehaviorTemplate]:
    if not BEHAVIOR_TEMPLATES:
        _init_behavior_templates()
    
    return {
        bid: template
        for bid, template in BEHAVIOR_TEMPLATES.items()
        if template.enabled
    }


def register_behavior_template(template: BehaviorTemplate, overwrite: bool = False) -> bool:
    if not BEHAVIOR_TEMPLATES:
        _init_behavior_templates()
    
    if template.behavior_id in BEHAVIOR_TEMPLATES and not overwrite:
        return False
    
    BEHAVIOR_TEMPLATES[template.behavior_id] = template
    return True


_init_behavior_templates()
