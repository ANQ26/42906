from typing import Set
from backend.app.models.schemas import RiskLevel


DEFAULT_FALLBACK_BEHAVIOR: str = "running"

VALID_RISK_LEVELS: Set[int] = {1, 2, 3}

MAX_RETRY_ATTEMPTS: int = 3

RETRY_BASE_WAIT: float = 2.0

API_TIMEOUT_SECONDS: float = 30.0

MAX_REQUESTS_PER_MINUTE: int = 60

MAX_REQUESTS_PER_HOUR: int = 1000

DEFAULT_SYSTEM_PROMPT: str = """你是一个专业的校园安全监控AI分析师，擅长分析监控异常行为并提供专业建议。
你的职责包括：
1. 分析检测到的异常行为
2. 评估风险等级
3. 提供详细的风险描述
4. 给出具体的处置建议
5. 生成事件的自然语言描述

请始终保持专业、客观、准确。"""

DEFAULT_TEMPERATURE: float = 0.7

DEFAULT_MAX_TOKENS: int = 1000

JSON_VALIDATION_ERRORS = {
    "missing_risk_level": "响应缺少 risk_level 字段",
    "invalid_risk_level": "risk_level 必须是 1-3 的整数",
    "missing_risk_description": "响应缺少 risk_description 字段",
    "missing_suggested_actions": "响应缺少 suggested_actions 字段",
    "invalid_suggested_actions": "suggested_actions 必须是字符串数组",
    "missing_event_summary": "响应缺少 event_summary 字段",
}

LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
