from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    database_url: str = "sqlite+aiosqlite:///./advisor.db"
    anomaly_check_interval: int = 30
    alert_threshold_response_time: float = 3000.0
    alert_threshold_satisfaction: float = 2.5
    alert_threshold_escalation: float = 0.4
    summary_turn_interval: int = 5

    class Config:
        env_file = ".env"


settings = Settings()