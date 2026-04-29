import json
import re
from typing import Any, Dict, Optional, Tuple, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class JsonParseResult:
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    raw_text: Optional[str] = None


def extract_json_from_text(text: str) -> Tuple[Optional[str], List[str]]:
    candidates = []
    
    json_block_pattern = r"```(?:json)?\s*(\{[\s\S]*?\})\s*```"
    for match in re.finditer(json_block_pattern, text, re.DOTALL):
        candidates.append(match.group(1).strip())
    
    bracket_pattern = r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}"
    for match in re.finditer(bracket_pattern, text):
        candidate = match.group(0)
        if candidate not in candidates:
            candidates.append(candidate)
    
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidate = text[first_brace:last_brace + 1].strip()
        if candidate not in candidates:
            candidates.insert(0, candidate)
    
    return candidates[0] if candidates else None, candidates


def try_parse_json(text: str) -> JsonParseResult:
    if not text or not text.strip():
        return JsonParseResult(
            success=False,
            error="Empty input text",
            raw_text=text
        )
    
    json_str, candidates = extract_json_from_text(text)
    
    if json_str is None:
        return JsonParseResult(
            success=False,
            error=f"No JSON found in text. Tried {len(candidates)} candidates.",
            raw_text=text
        )
    
    parse_errors = []
    
    for candidate in [json_str] + [c for c in candidates if c != json_str]:
        try:
            cleaned = candidate.strip()
            cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
            cleaned = re.sub(r"//.*$", "", cleaned, flags=re.MULTILINE)
            cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)
            
            data = json.loads(cleaned)
            
            if not isinstance(data, dict):
                parse_errors.append(f"Parsed JSON is not an object: {type(data)}")
                continue
            
            return JsonParseResult(
                success=True,
                data=data,
                raw_text=text
            )
            
        except json.JSONDecodeError as e:
            parse_errors.append(f"JSONDecodeError: {str(e)}")
            continue
        except Exception as e:
            parse_errors.append(f"Unexpected error: {str(e)}")
            continue
    
    return JsonParseResult(
        success=False,
        error=f"Failed to parse JSON after {len(parse_errors)} attempts. Last error: {parse_errors[-1] if parse_errors else 'Unknown'}",
        raw_text=text
    )


def validate_semantic_analysis_response(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors = []
    warnings = []
    
    if "risk_level" not in data:
        errors.append("Missing required field: 'risk_level'")
    else:
        risk_level = data["risk_level"]
        if not isinstance(risk_level, (int, float)):
            try:
                data["risk_level"] = int(risk_level)
            except (ValueError, TypeError):
                errors.append(f"risk_level must be a number, got {type(risk_level)}")
        else:
            if risk_level not in {1, 2, 3}:
                errors.append(f"risk_level must be 1, 2, or 3, got {risk_level}")
    
    if "risk_description" not in data:
        errors.append("Missing required field: 'risk_description'")
    elif not isinstance(data["risk_description"], str) or len(data["risk_description"].strip()) == 0:
        warnings.append("risk_description is empty")
    
    if "suggested_actions" not in data:
        errors.append("Missing required field: 'suggested_actions'")
    elif not isinstance(data["suggested_actions"], list):
        if isinstance(data["suggested_actions"], str):
            data["suggested_actions"] = [data["suggested_actions"]]
            warnings.append("suggested_actions was a string, converted to list")
        else:
            errors.append(f"suggested_actions must be a list, got {type(data['suggested_actions'])}")
    else:
        invalid_items = [i for i, item in enumerate(data["suggested_actions"]) if not isinstance(item, str)]
        if invalid_items:
            warnings.append(f"suggested_actions contains non-string items at indices: {invalid_items}")
            data["suggested_actions"] = [
                str(item) if not isinstance(item, str) else item
                for item in data["suggested_actions"]
            ]
    
    if "event_summary" not in data:
        errors.append("Missing required field: 'event_summary'")
    elif not isinstance(data["event_summary"], str) or len(data["event_summary"].strip()) == 0:
        warnings.append("event_summary is empty")
    
    is_valid = len(errors) == 0
    
    for warning in warnings:
        logger.warning(f"Semantic analysis validation warning: {warning}")
    
    return is_valid, errors


def sanitize_and_defaults(
    data: Dict[str, Any],
    behavior_risk_level: int,
    behavior_name: str
) -> Dict[str, Any]:
    result = data.copy()
    
    if "risk_level" not in result or result["risk_level"] not in {1, 2, 3}:
        logger.warning(f"Using fallback risk_level: {behavior_risk_level}")
        result["risk_level"] = behavior_risk_level
    
    if "risk_description" not in result or not result.get("risk_description"):
        result["risk_description"] = f"检测到{behavior_name}行为，请关注。"
    
    if "suggested_actions" not in result or not isinstance(result["suggested_actions"], list):
        result["suggested_actions"] = ["请核查异常情况", "通知相关人员处理", "记录事件详情"]
    
    if "event_summary" not in result or not result.get("event_summary"):
        result["event_summary"] = f"检测到{behavior_name}行为。"
    
    return result


def parse_semantic_analysis_response(
    text: str,
    behavior_risk_level: int,
    behavior_name: str
) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    parse_result = try_parse_json(text)
    
    if not parse_result.success:
        logger.error(f"Failed to parse LLM response: {parse_result.error}")
        return None, [parse_result.error or "Unknown parse error"]
    
    data = parse_result.data
    
    is_valid, errors = validate_semantic_analysis_response(data)
    
    if not is_valid:
        logger.warning(f"Semantic analysis validation errors: {errors}")
    
    sanitized = sanitize_and_defaults(data, behavior_risk_level, behavior_name)
    
    return sanitized, errors
