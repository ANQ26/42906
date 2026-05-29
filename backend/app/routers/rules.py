from fastapi import APIRouter, Query, HTTPException, Body
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.app.models.schemas import (
    BehaviorRule, RuleEvaluationResult, BehaviorRuleCondition,
    BehaviorRuleAction, RiskLevel
)
from backend.app.services.rules_service import rules_service

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("/", response_model=List[BehaviorRule])
async def get_rules(
    behavior_type: Optional[str] = None,
    is_enabled: Optional[bool] = None,
    limit: int = Query(100, ge=1, le=500)
):
    return await rules_service.get_rules(
        behavior_type=behavior_type,
        is_enabled=is_enabled
    )


@router.get("/{rule_id}", response_model=BehaviorRule)
async def get_rule(rule_id: str):
    rule = await rules_service.get_rule_by_id(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.post("/", response_model=BehaviorRule)
async def create_rule(rule: BehaviorRule):
    return await rules_service.create_rule(rule)


@router.put("/{rule_id}", response_model=BehaviorRule)
async def update_rule(rule_id: str, updates: Dict[str, Any] = Body(...)):
    rule = await rules_service.update_rule(rule_id, updates)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.delete("/{rule_id}")
async def delete_rule(rule_id: str):
    success = await rules_service.delete_rule(rule_id)
    if not success:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {"status": "success", "message": "Rule deleted"}


@router.put("/{rule_id}/toggle", response_model=BehaviorRule)
async def toggle_rule(rule_id: str, is_enabled: bool = Body(..., embed=True)):
    rule = await rules_service.toggle_rule(rule_id, is_enabled)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.post("/evaluate", response_model=List[RuleEvaluationResult])
async def evaluate_rules(data: Dict[str, Any] = Body(...)):
    return await rules_service.evaluate_rules(data)


@router.post("/{rule_id}/evaluate", response_model=RuleEvaluationResult)
async def evaluate_rule(rule_id: str, data: Dict[str, Any] = Body(...)):
    result = await rules_service.evaluate_rule_by_id(rule_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Rule not found")
    return result


@router.post("/execute")
async def execute_actions(
    evaluation_results: List[RuleEvaluationResult],
    context: Optional[Dict[str, Any]] = None
):
    results = await rules_service.execute_actions(evaluation_results, context or {})
    return {"executed_actions": len(results), "results": results}


@router.get("/operators")
async def get_available_operators():
    return {
        "operators": [
            {"operator": "gt", "name": "大于", "description": "field > value"},
            {"operator": "lt", "name": "小于", "description": "field < value"},
            {"operator": "gte", "name": "大于等于", "description": "field >= value"},
            {"operator": "lte", "name": "小于等于", "description": "field <= value"},
            {"operator": "eq", "name": "等于", "description": "field == value"},
            {"operator": "neq", "name": "不等于", "description": "field != value"},
            {"operator": "contains", "name": "包含", "description": "value in field"},
            {"operator": "not_contains", "name": "不包含", "description": "value not in field"},
            {"operator": "starts_with", "name": "开头是", "description": "field starts with value"},
            {"operator": "ends_with", "name": "结尾是", "description": "field ends with value"}
        ]
    }


@router.get("/fields")
async def get_available_fields():
    return {
        "fields": [
            {"field": "person_count", "name": "人员数量", "type": "integer"},
            {"field": "risk_level", "name": "风险等级", "type": "integer (1-3)"},
            {"field": "behavior_type", "name": "行为类型", "type": "string"},
            {"field": "confidence", "name": "置信度", "type": "float (0-1)"},
            {"field": "location", "name": "位置", "type": "string"},
            {"field": "time_of_day", "name": "时间", "type": "integer (0-23)"},
            {"field": "involved_persons", "name": "涉及人数", "type": "integer"},
            {"field": "has_abnormal", "name": "是否异常", "type": "boolean"}
        ]
    }


@router.get("/actions")
async def get_available_actions():
    return {
        "actions": [
            {"action": "alert_high_risk", "name": "高风险告警", "description": "创建高风险告警"},
            {"action": "push_notification", "name": "推送通知", "description": "推送通知到移动端"},
            {"action": "escalate_risk", "name": "升级风险", "description": "提升风险等级"},
            {"action": "trigger_emergency", "name": "触发应急", "description": "触发应急响应流程"},
            {"action": "broadcast_warning", "name": "广播警告", "description": "通过广播系统发布警告"},
            {"action": "notify_security", "name": "通知安保", "description": "通知安保人员"},
            {"action": "notify_night_security", "name": "通知夜间安保", "description": "通知夜间值班安保"},
            {"action": "mark_for_review", "name": "标记复核", "description": "标记事件需要人工复核"},
            {"action": "enhanced_monitoring", "name": "加强监控", "description": "加强对该区域的监控"}
        ]
    }


@router.get("/statistics")
async def get_rule_statistics(days: int = Query(7, ge=1, le=30)):
    return await rules_service.get_rule_statistics(days=days)
