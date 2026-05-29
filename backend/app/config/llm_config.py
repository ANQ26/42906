from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from pydantic import Field, field_validator, ValidationInfo
from backend.app.config.constants import (
    API_TIMEOUT_SECONDS,
    MAX_RETRY_ATTEMPTS,
    RETRY_BASE_WAIT,
    DEFAULT_TEMPERATURE,
    DEFAULT_MAX_TOKENS,
    DEFAULT_SYSTEM_PROMPT,
    MAX_REQUESTS_PER_MINUTE,
    MAX_REQUESTS_PER_HOUR
)
from backend.app.config.settings import settings


@dataclass
class LLMConfig:
    api_key: Optional[str] = None
    model: str = "gpt-3.5-turbo"
    base_url: Optional[str] = None
    
    timeout: float = API_TIMEOUT_SECONDS
    max_retries: int = MAX_RETRY_ATTEMPTS
    retry_base_wait: float = RETRY_BASE_WAIT
    
    temperature: float = DEFAULT_TEMPERATURE
    max_tokens: int = DEFAULT_MAX_TOKENS
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    
    rate_limit_per_minute: int = MAX_REQUESTS_PER_MINUTE
    rate_limit_per_hour: int = MAX_REQUESTS_PER_HOUR
    
    enabled: bool = True
    fallback_to_template: bool = True
    
    extra_kwargs: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.api_key is None and settings.OPENAI_API_KEY:
            self.api_key = settings.OPENAI_API_KEY
        
        if self.model == "gpt-3.5-turbo" and settings.OPENAI_MODEL:
            self.model = settings.OPENAI_MODEL
    
    def is_configured(self) -> bool:
        return self.api_key is not None and len(self.api_key.strip()) > 0
    
    def get_client_kwargs(self) -> Dict[str, Any]:
        kwargs = {
            "api_key": self.api_key,
            "timeout": self.timeout,
        }
        if self.base_url:
            kwargs["base_url"] = self.base_url
        kwargs.update(self.extra_kwargs)
        return kwargs
    
    def get_completion_kwargs(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
    
    def validate(self) -> Dict[str, Any]:
        errors = []
        warnings = []
        
        if not self.api_key:
            errors.append("API key is not configured")
        
        if not self.model or len(self.model.strip()) == 0:
            errors.append("Model name is required")
        
        if self.temperature < 0 or self.temperature > 2:
            warnings.append(f"Temperature {self.temperature} is outside recommended range [0, 2]")
        
        if self.max_retries < 0:
            errors.append("max_retries must be non-negative")
        
        if self.timeout <= 0:
            errors.append("timeout must be positive")
        
        if self.rate_limit_per_minute <= 0:
            warnings.append("rate_limit_per_minute should be positive for rate limiting")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }


llm_config = LLMConfig()


def validate_llm_config() -> Dict[str, Any]:
    return llm_config.validate()


def create_llm_config(
    api_key: Optional[str] = None,
    model: str = "gpt-3.5-turbo",
    **kwargs
) -> LLMConfig:
    return LLMConfig(
        api_key=api_key,
        model=model,
        **kwargs
    )
