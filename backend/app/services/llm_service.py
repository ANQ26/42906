import asyncio
import random
from typing import Optional
from backend.app.config import settings
from backend.app.models.schemas import (
    AbnormalBehavior,
    SemanticAnalysis,
    RiskLevel
)


class LLMService:
    def __init__(self):
        self._behavior_templates = {
            "fighting": {
                "risk_description": "检测到多人暴力冲突行为，存在严重安全隐患，可能造成人员受伤。",
                "suggested_actions": [
                    "立即通知安保人员前往现场处置",
                    "通过监控系统实时跟踪事态发展",
                    "联系学校领导和医护人员准备",
                    "保存完整监控录像作为证据"
                ],
                "summaries": [
                    "监控画面显示{}区域有{}名学生发生肢体冲突，动作剧烈，疑似斗殴行为。",
                    "在{}监测到多人聚集并发生推搡、打斗动作，检测系统已自动识别为追逐斗殴行为。",
                    "{}区域检测到异常激烈的肢体接触，根据动作特征判定为斗殴行为，风险等级高。"
                ]
            },
            "climbing": {
                "risk_description": "检测到人员攀爬危险区域，可能存在坠落风险，属于违规行为。",
                "suggested_actions": [
                    "通过广播警告攀爬人员停止危险行为",
                    "通知安保人员前往劝导和制止",
                    "检查该区域安全防护设施是否完善",
                    "记录事件并进行安全警示教育"
                ],
                "summaries": [
                    "在{}区域检测到有人正在攀爬围栏/墙体，属于违规攀爬行为，存在坠落危险。",
                    "监控系统识别到人员在{}进行攀爬动作，该区域禁止攀爬，存在安全隐患。",
                    "{}区域检测到攀爬行为，人员正在翻越障碍物，已触发违规告警。"
                ]
            },
            "weapon": {
                "risk_description": "检测到人员携带疑似危险物品，可能对他人安全构成威胁。",
                "suggested_actions": [
                    "密切监控携带物品人员的动向",
                    "通知安保人员携带装备前往核查",
                    "提醒周围人员注意安全",
                    "准备应急处置预案"
                ],
                "summaries": [
                    "在{}区域检测到人员携带疑似危险物品（刀具/棍棒），系统判定为高风险行为。",
                    "监控识别到人员在{}持有可疑物品，形状特征符合危险物品类型。",
                    "{}区域检测到危险物品携带行为，相关人员正在移动，请立即核查。"
                ]
            },
            "running": {
                "risk_description": "检测到人员异常奔跑，可能存在紧急情况或追逐行为。",
                "suggested_actions": [
                    "观察奔跑人员的去向和原因",
                    "检查是否有其他异常情况伴随",
                    "必要时通知安保人员关注",
                    "记录事件以便后续分析"
                ],
                "summaries": [
                    "在{}区域检测到人员快速奔跑，行为异常，可能存在紧急情况。",
                    "监控系统识别到{}区域有人以异常速度移动，疑似紧急奔跑行为。",
                    "{}区域检测到异常奔跑行为，请关注是否有其他异常情况。"
                ]
            },
            "loitering": {
                "risk_description": "检测到人员在敏感区域长时间徘徊，可能存在可疑行为。",
                "suggested_actions": [
                    "持续监控该人员行为",
                    "记录停留时间和活动范围",
                    "如行为持续异常通知安保人员",
                    "核查该区域近期是否有安全事件"
                ],
                "summaries": [
                    "在{}区域检测到人员长时间徘徊，已超过正常停留时间，存在可疑行为。",
                    "监控系统识别到人员在{}区域逗留超过阈值，判定为异常徘徊行为。",
                    "{}区域检测到可疑徘徊行为，人员在同一区域反复移动，请关注。"
                ]
            },
            "crowd": {
                "risk_description": "检测到大量人员聚集，可能引发踩踏或冲突风险。",
                "suggested_actions": [
                    "监控聚集人群的动向和情绪",
                    "通知安保人员前往维持秩序",
                    "检查疏散通道是否畅通",
                    "准备人群疏导预案"
                ],
                "summaries": [
                    "在{}区域检测到大量人员聚集，人数超过预警阈值，存在安全风险。",
                    "监控系统识别到{}区域人群密度过高，已触发人群聚集告警。",
                    "{}区域检测到异常聚集行为，大量人员正在集结，请关注秩序情况。"
                ]
            }
        }
    
    async def analyze_behavior(
        self,
        behavior: AbnormalBehavior,
        use_api: bool = False
    ) -> SemanticAnalysis:
        if use_api and settings.OPENAI_API_KEY:
            return await self._analyze_with_api(behavior)
        
        return await self._analyze_with_template(behavior)
    
    async def _analyze_with_template(self, behavior: AbnormalBehavior) -> SemanticAnalysis:
        await asyncio.sleep(0.1)
        
        template = self._behavior_templates.get(behavior.behavior_id, self._behavior_templates["running"])
        
        location = behavior.location or "监控区域"
        person_count = len(behavior.involved_persons)
        summary_template = random.choice(template["summaries"])
        summary = summary_template.format(location, person_count)
        
        return SemanticAnalysis(
            risk_level=behavior.risk_level,
            risk_description=template["risk_description"],
            suggested_actions=template["suggested_actions"],
            event_summary=summary,
            raw_analysis=None
        )
    
    async def _analyze_with_api(self, behavior: AbnormalBehavior) -> SemanticAnalysis:
        try:
            from openai import AsyncOpenAI
            
            if not settings.OPENAI_API_KEY:
                return await self._analyze_with_template(behavior)
            
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            
            prompt = f"""你是一个校园安全监控AI分析师。请分析以下异常行为检测结果：

行为类型：{behavior.behavior_name}
风险等级：{behavior.risk_level}
置信度：{behavior.confidence}
涉及人数：{len(behavior.involved_persons)}
位置：{behavior.location or '未知'}
行为描述：{behavior.description}

请以JSON格式返回以下信息：
{{
    "risk_level": 1-3的整数(1低风险, 2中风险, 3高风险),
    "risk_description": "详细的风险描述",
    "suggested_actions": ["建议措施1", "建议措施2", "建议措施3", "建议措施4"],
    "event_summary": "对事件的自然语言描述"
}}
"""
            
            response = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个专业的校园安全监控AI分析师，擅长分析监控异常行为并提供专业建议。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            
            import json
            result_text = response.choices[0].message.content
            
            try:
                json_start = result_text.find('{')
                json_end = result_text.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    result_json = json.loads(result_text[json_start:json_end])
                    
                    return SemanticAnalysis(
                        risk_level=RiskLevel(result_json.get("risk_level", behavior.risk_level)),
                        risk_description=result_json.get("risk_description", behavior.description),
                        suggested_actions=result_json.get("suggested_actions", ["请核查异常情况"]),
                        event_summary=result_json.get("event_summary", f"检测到{behavior.behavior_name}行为"),
                        raw_analysis=result_text
                    )
            except json.JSONDecodeError:
                pass
            
            return await self._analyze_with_template(behavior)
            
        except Exception as e:
            return await self._analyze_with_template(behavior)


llm_service = LLMService()
