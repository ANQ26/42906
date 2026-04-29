import asyncio
import random
import time
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError

from backend.app.config import (
    llm_config,
    BEHAVIOR_TEMPLATES,
    get_behavior_template,
    get_default_template,
    validate_behavior_type,
    VALID_RISK_LEVELS,
    DEFAULT_FALLBACK_BEHAVIOR,
    RiskLevel
)
from backend.app.models.schemas import (
    AbnormalBehavior,
    SemanticAnalysis
)
from backend.app.utils.json_utils import (
    parse_semantic_analysis_response,
    JsonParseResult,
    try_parse_json
)
from backend.app.utils.retry_utils import (
    RetryStats,
    AsyncRateLimiter,
    ErrorTracker,
    CircuitBreaker,
    global_retry_stats,
    global_rate_limiter,
    global_error_tracker,
    global_circuit_breaker
)

logger = logging.getLogger(__name__)


@dataclass
class LLMServiceStats:
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    template_fallbacks: int = 0
    total_latency_ms: float = 0.0
    requests_by_behavior: Dict[str, int] = field(default_factory=dict)
    errors_by_type: Dict[str, int] = field(default_factory=dict)
    
    def record_request(
        self,
        success: bool,
        behavior_id: str,
        latency_ms: float,
        used_template: bool = False,
        error_type: Optional[str] = None
    ):
        self.total_requests += 1
        self.total_latency_ms += latency_ms
        
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
        
        if used_template:
            self.template_fallbacks += 1
        
        self.requests_by_behavior[behavior_id] = self.requests_by_behavior.get(behavior_id, 0) + 1
        
        if error_type:
            self.errors_by_type[error_type] = self.errors_by_type.get(error_type, 0) + 1
    
    @property
    def average_latency_ms(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.total_latency_ms / self.total_requests
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests
    
    def get_summary(self) -> Dict[str, Any]:
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "template_fallbacks": self.template_fallbacks,
            "success_rate_pct": round(self.success_rate * 100, 2),
            "average_latency_ms": round(self.average_latency_ms, 2),
            "requests_by_behavior": self.requests_by_behavior.copy(),
            "errors_by_type": self.errors_by_type.copy()
        }


class LLMService:
    def __init__(
        self,
        config=None,
        rate_limiter: Optional[AsyncRateLimiter] = None,
        error_tracker: Optional[ErrorTracker] = None,
        circuit_breaker: Optional[CircuitBreaker] = None
    ):
        self._config = config or llm_config
        self._client: Optional[AsyncOpenAI] = None
        self._initialized = False
        self._client_initialized = False
        
        self._stats = LLMServiceStats()
        self._rate_limiter = rate_limiter or global_rate_limiter
        self._error_tracker = error_tracker or global_error_tracker
        self._circuit_breaker = circuit_breaker or global_circuit_breaker
        
        self._validate_config()
        self._init_client()
        
        logger.info(
            f"LLMService initialized. "
            f"Model: {self._config.model}, "
            f"API configured: {self._config.is_configured()}, "
            f"Fallback enabled: {self._config.fallback_to_template}"
        )
    
    def _validate_config(self) -> None:
        validation = self._config.validate()
        
        if not validation["valid"]:
            for error in validation["errors"]:
                logger.error(f"LLM Config Error: {error}")
            
            if self._config.fallback_to_template:
                logger.warning("LLM config invalid, falling back to template mode")
            else:
                raise ValueError(f"LLM configuration invalid: {validation['errors']}")
        
        for warning in validation.get("warnings", []):
            logger.warning(f"LLM Config Warning: {warning}")
    
    def _init_client(self) -> None:
        if not self._config.is_configured():
            logger.info("LLM API key not configured, using template-only mode")
            self._client_initialized = False
            return
        
        try:
            client_kwargs = self._config.get_client_kwargs()
            self._client = AsyncOpenAI(**client_kwargs)
            self._client_initialized = True
            self._initialized = True
            logger.info(f"OpenAI client initialized with model: {self._config.model}")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            if self._config.fallback_to_template:
                logger.warning("Will use template fallback for all requests")
                self._client_initialized = False
            else:
                raise
    
    def _validate_input(
        self,
        behavior: AbnormalBehavior
    ) -> Tuple[bool, str]:
        if behavior is None:
            return False, "AbnormalBehavior cannot be None"
        
        if not behavior.behavior_id:
            return False, "behavior_id cannot be empty"
        
        if not validate_behavior_type(behavior.behavior_id):
            logger.warning(
                f"Unknown behavior type: {behavior.behavior_id}, "
                f"will use default template"
            )
        
        if behavior.risk_level not in VALID_RISK_LEVELS:
            logger.warning(
                f"Invalid risk_level: {behavior.risk_level}, "
                f"valid levels: {VALID_RISK_LEVELS}"
            )
        
        if behavior.confidence < 0 or behavior.confidence > 1:
            logger.warning(
                f"Confidence {behavior.confidence} outside normal range [0, 1]"
            )
        
        return True, ""
    
    def _generate_from_template(
        self,
        behavior: AbnormalBehavior
    ) -> SemanticAnalysis:
        start_time = time.time()
        
        template = get_behavior_template(behavior.behavior_id)
        if template is None:
            template = get_default_template()
            logger.warning(
                f"No template found for behavior '{behavior.behavior_id}', "
                f"using default: {template.behavior_id}"
            )
        
        location = behavior.location or "监控区域"
        person_count = len(behavior.involved_persons)
        
        try:
            summary = template.get_summary(location, person_count)
        except Exception as e:
            logger.error(f"Error generating summary from template: {e}")
            summary = f"在{location}区域检测到{behavior.behavior_name}行为。"
        
        latency_ms = (time.time() - start_time) * 1000
        
        self._stats.record_request(
            success=True,
            behavior_id=behavior.behavior_id,
            latency_ms=latency_ms,
            used_template=True
        )
        
        result = SemanticAnalysis(
            risk_level=RiskLevel(behavior.risk_level),
            risk_description=template.risk_description,
            suggested_actions=template.suggested_actions.copy(),
            event_summary=summary,
            raw_analysis=None
        )
        
        logger.debug(
            f"Template analysis completed for {behavior.behavior_id} "
            f"in {latency_ms:.2f}ms"
        )
        
        return result
    
    async def _call_api_with_retry(
        self,
        behavior: AbnormalBehavior,
        max_retries: Optional[int] = None
    ) -> SemanticAnalysis:
        max_retries = max_retries if max_retries is not None else self._config.max_retries
        base_wait = self._config.retry_base_wait
        
        last_exception: Optional[Exception] = None
        
        for attempt in range(max_retries + 1):
            try:
                can_execute, circuit_reason = await self._circuit_breaker.can_execute()
                if not can_execute:
                    logger.warning(f"Circuit breaker open: {circuit_reason}")
                    raise ConnectionError(circuit_reason)
                
                can_acquire, rate_reason = await self._rate_limiter.acquire()
                if not can_acquire:
                    logger.warning(f"Rate limit exceeded: {rate_reason}")
                    if attempt < max_retries:
                        wait_time = base_wait * (2 ** attempt)
                        logger.info(f"Waiting {wait_time:.1f}s before retry {attempt + 1}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        raise RateLimitError(
                            message=rate_reason,
                            body=None,
                            response=None
                        )
                
                return await self._execute_api_call(behavior)
                
            except AuthenticationError as e:
                last_exception = e
                logger.error(f"Authentication failed (attempt {attempt + 1}): {e}")
                await self._error_tracker.record_error(e, {"attempt": attempt})
                await self._circuit_breaker.record_failure(e)
                break
                
            except RateLimitError as e:
                last_exception = e
                logger.warning(f"Rate limit error (attempt {attempt + 1}): {e}")
                await self._error_tracker.record_error(e, {"attempt": attempt})
                
                if attempt < max_retries:
                    wait_time = base_wait * (2 ** attempt)
                    logger.info(f"Rate limited, waiting {wait_time:.1f}s before retry")
                    await asyncio.sleep(wait_time)
                else:
                    await self._circuit_breaker.record_failure(e)
                    
            except (APIConnectionError, APIError) as e:
                last_exception = e
                logger.error(f"API error (attempt {attempt + 1}/{max_retries + 1}): {e}")
                await self._error_tracker.record_error(e, {"attempt": attempt})
                
                if attempt < max_retries:
                    wait_time = base_wait * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time:.1f}s...")
                    await asyncio.sleep(wait_time)
                else:
                    await self._circuit_breaker.record_failure(e)
                    
            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error (attempt {attempt + 1}): {e}")
                await self._error_tracker.record_error(e, {"attempt": attempt})
                await self._circuit_breaker.record_failure(e)
                break
        
        if self._config.fallback_to_template:
            logger.warning(
                f"All {max_retries + 1} API attempts failed. "
                f"Falling back to template analysis. Last error: {last_exception}"
            )
            return self._generate_from_template(behavior)
        
        raise RuntimeError(
            f"LLM API call failed after {max_retries + 1} attempts. "
            f"Last error: {last_exception}"
        ) from last_exception
    
    def _build_prompt(self, behavior: AbnormalBehavior) -> str:
        location = behavior.location or "未知"
        person_count = len(behavior.involved_persons)
        
        prompt = f"""你是一个专业的校园安全监控AI分析师。请分析以下异常行为检测结果：

行为ID：{behavior.behavior_id}
行为类型：{behavior.behavior_name}
风险等级：{behavior.risk_level} (1=低风险, 2=中风险, 3=高风险)
检测置信度：{behavior.confidence:.1%}
涉及人数：{person_count}
检测位置：{location}
行为描述：{behavior.description}

请以严格的JSON格式返回以下信息，不要包含任何其他文字：
{{
    "risk_level": 1-3的整数(请根据实际情况评估，可以与输入不同),
    "risk_description": "详细的风险描述，20-50字",
    "suggested_actions": ["具体建议措施1", "具体建议措施2", "具体建议措施3", "具体建议措施4"],
    "event_summary": "对事件的自然语言描述，30-80字，包含位置和涉及人数"
}}

重要要求：
1. 只返回JSON格式，不要有Markdown代码块标记
2. 所有字段都是必需的
3. suggested_actions必须是字符串数组，包含4项具体建议
4. risk_level必须是1、2或3的整数"""
        
        return prompt
    
    async def _execute_api_call(
        self,
        behavior: AbnormalBehavior
    ) -> SemanticAnalysis:
        if not self._client_initialized or self._client is None:
            raise RuntimeError("OpenAI client not initialized")
        
        start_time = time.time()
        
        prompt = self._build_prompt(behavior)
        
        completion_kwargs = self._config.get_completion_kwargs()
        
        try:
            response = await self._client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": self._config.system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                **completion_kwargs
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            result_text = response.choices[0].message.content
            logger.debug(
                f"LLM API response received for {behavior.behavior_id} "
                f"in {latency_ms:.2f}ms"
            )
            
            parsed_data, errors = parse_semantic_analysis_response(
                result_text,
                behavior.risk_level,
                behavior.behavior_name
            )
            
            if parsed_data is None:
                logger.error(f"Failed to parse LLM response: {errors}")
                raise ValueError(f"LLM response parsing failed: {errors}")
            
            await self._circuit_breaker.record_success()
            
            result = SemanticAnalysis(
                risk_level=RiskLevel(parsed_data.get("risk_level", behavior.risk_level)),
                risk_description=parsed_data.get(
                    "risk_description",
                    f"检测到{behavior.behavior_name}行为"
                ),
                suggested_actions=parsed_data.get(
                    "suggested_actions",
                    ["请核查异常情况"]
                ),
                event_summary=parsed_data.get(
                    "event_summary",
                    f"检测到{behavior.behavior_name}行为"
                ),
                raw_analysis=result_text
            )
            
            self._stats.record_request(
                success=True,
                behavior_id=behavior.behavior_id,
                latency_ms=latency_ms,
                used_template=False
            )
            
            global_retry_stats.record_call(
                success=True,
                latency_ms=latency_ms
            )
            
            logger.info(
                f"LLM analysis completed for {behavior.behavior_id} "
                f"in {latency_ms:.2f}ms, "
                f"risk_level: {result.risk_level}"
            )
            
            return result
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            
            self._stats.record_request(
                success=False,
                behavior_id=behavior.behavior_id,
                latency_ms=latency_ms,
                used_template=False,
                error_type=type(e).__name__
            )
            
            global_retry_stats.record_call(
                success=False,
                latency_ms=latency_ms,
                exception=e
            )
            
            raise
    
    async def analyze_behavior(
        self,
        behavior: AbnormalBehavior,
        use_api: bool = False
    ) -> SemanticAnalysis:
        request_start_time = time.time()
        
        is_valid, error_msg = self._validate_input(behavior)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            if self._config.fallback_to_template:
                return self._generate_from_template(behavior)
            raise ValueError(error_msg)
        
        use_api_flag = use_api and self._config.is_configured() and self._client_initialized
        
        logger.debug(
            f"Analyzing behavior: {behavior.behavior_id}, "
            f"use_api={use_api_flag}, "
            f"risk_level={behavior.risk_level}"
        )
        
        if use_api_flag:
            try:
                result = await self._call_api_with_retry(behavior)
                total_time = (time.time() - request_start_time) * 1000
                logger.debug(
                    f"Total analysis time for {behavior.behavior_id}: "
                    f"{total_time:.2f}ms"
                )
                return result
            except Exception as e:
                logger.error(f"API analysis failed: {e}")
                if self._config.fallback_to_template:
                    logger.info("Falling back to template analysis")
                    return self._generate_from_template(behavior)
                raise
        
        return self._generate_from_template(behavior)
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "service_stats": self._stats.get_summary(),
            "rate_limiter": self._rate_limiter.get_stats(),
            "circuit_breaker": self._circuit_breaker.get_status(),
            "config": {
                "model": self._config.model,
                "timeout": self._config.timeout,
                "max_retries": self._config.max_retries,
                "api_configured": self._config.is_configured(),
                "fallback_enabled": self._config.fallback_to_template
            }
        }
    
    async def get_error_stats(self, last_minutes: int = 60) -> Dict[str, Any]:
        return await self._error_tracker.get_error_stats(last_minutes)
    
    def health_check(self) -> Dict[str, Any]:
        return {
            "healthy": self._client_initialized or self._config.fallback_to_template,
            "client_initialized": self._client_initialized,
            "fallback_available": self._config.fallback_to_template,
            "stats": self.get_stats()
        }


llm_service = LLMService()
