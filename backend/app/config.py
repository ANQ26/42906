from pydantic_settings import BaseSettings
from typing import List, Optional
from pathlib import Path


class Settings(BaseSettings):
    APP_NAME: str = "校园异常行为智能分析系统"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    
    DATA_DIR: Path = Path(__file__).parent.parent / "data"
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
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    
    ALERT_COOLDOWN_SECONDS: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
