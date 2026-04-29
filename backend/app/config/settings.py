from pydantic_settings import BaseSettings
from typing import List, Optional
from pathlib import Path
import logging
import sys


logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    APP_NAME: str = "校园异常行为智能分析系统"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    
    DATA_DIR: Path = Path(__file__).parent.parent.parent / "data"
    ALERTS_FILE: Path = DATA_DIR / "alerts.json"
    EVENTS_FILE: Path = DATA_DIR / "events.json"
    
    DETECTION_FRAME_RATE: int = 5
    DETECTION_CONFIDENCE_THRESHOLD: float = 0.5
    
    ABNORMAL_BEHAVIORS: List[dict] = [
        {"id": "fighting", "name": "追逐斗殴", "risk_level": 3, "description": "多人暴力冲突行为"},
        {"id": "climbing", "name": "违规攀爬", "risk_level": 2, "description": "攀爬危险区域或设施"},
        {"id": "weapon", "name": "危险物品携带", "risk_level": 3, "description": "携带刀具、棍棒等危险物品"},
        {"id": "running", "name": "异常奔跑", "risk_level": 1, "description": "人员快速移动可能存在异常"},
        {"id": "loitering", "name": "异常徘徊", "risk_level": 1, "description": "人员在敏感区域长时间逗留"},
        {"id": "crowd", "name": "人群聚集", "risk_level": 2, "description": "大量人员聚集可能引发安全问题"},
    ]
    
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_TIMEOUT: float = 30.0
    
    LLM_MAX_RETRIES: int = 3
    LLM_RETRY_BASE_WAIT: float = 2.0
    
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000
    
    ALERT_COOLDOWN_SECONDS: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"
    
    def validate_config(self) -> dict:
        errors = []
        warnings = []
        
        if self.DETECTION_CONFIDENCE_THRESHOLD < 0 or self.DETECTION_CONFIDENCE_THRESHOLD > 1:
            errors.append(f"DETECTION_CONFIDENCE_THRESHOLD must be between 0 and 1, got {self.DETECTION_CONFIDENCE_THRESHOLD}")
        
        if self.DETECTION_FRAME_RATE <= 0:
            errors.append(f"DETECTION_FRAME_RATE must be positive, got {self.DETECTION_FRAME_RATE}")
        
        if self.ALERT_COOLDOWN_SECONDS < 0:
            warnings.append(f"ALERT_COOLDOWN_SECONDS is {self.ALERT_COOLDOWN_SECONDS}, alerts may be triggered too frequently")
        
        if self.RATE_LIMIT_PER_MINUTE <= 0:
            warnings.append("Rate limiting disabled due to RATE_LIMIT_PER_MINUTE <= 0")
        
        for i, behavior in enumerate(self.ABNORMAL_BEHAVIORS):
            if not isinstance(behavior, dict):
                errors.append(f"ABNORMAL_BEHAVIORS[{i}] must be a dict")
                continue
            
            required_keys = ["id", "name", "risk_level", "description"]
            for key in required_keys:
                if key not in behavior:
                    errors.append(f"ABNORMAL_BEHAVIORS[{i}] missing required key: {key}")
            
            if "risk_level" in behavior:
                risk = behavior["risk_level"]
                if risk not in {1, 2, 3}:
                    errors.append(f"ABNORMAL_BEHAVIORS[{i}] risk_level must be 1, 2, or 3, got {risk}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }


def setup_logging(settings: Settings) -> None:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    
    formatter = logging.Formatter(
        fmt=settings.LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)
    
    for name in ["uvicorn", "uvicorn.access", "uvicorn.error", "fastapi"]:
        logger_instance = logging.getLogger(name)
        logger_instance.setLevel(log_level)
        logger_instance.handlers = [console_handler]
    
    logger.info(f"Logging initialized with level: {settings.LOG_LEVEL.upper()}")


settings = Settings()

config_validation = settings.validate_config()
if not config_validation["valid"]:
    for error in config_validation["errors"]:
        logger.error(f"Configuration error: {error}")
    raise ValueError("Invalid configuration. Please check the errors above.")

for warning in config_validation.get("warnings", []):
    logger.warning(f"Configuration warning: {warning}")

settings.DATA_DIR.mkdir(parents=True, exist_ok=True)

setup_logging(settings)
