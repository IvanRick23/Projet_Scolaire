from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    SECRET_KEY: str = "cle_secrete_pour_le_dev_a_changer_absolument"
    DATABASE_URL: str = "sqlite:///./passage.db"
    SCHOOL_TZ: str = "Africa/Douala"
    SESSION_TTL_HOURS: int = 8
    LOGIN_MAX_ATTEMPTS: int = 5
    CODE_VALIDITY_SECONDS: int = 60
    CLOCK_SUSPECT_SECONDS: int = 600
    GRACE_MINUTES: int = 10
    SMS_DAILY_CAP_PER_STUDENT: int = 2

    # IA
    AI_API_KEY: Optional[str] = None
    AI_MODEL: str = "gemini-2.5-flash"
    AI_DAILY_CALL_CAP: int = 20
    AI_DAILY_BUDGET: float = 1.00
    AI_PRICE_IN_PER_MTOK: float = 0.10
    AI_PRICE_OUT_PER_MTOK: float = 0.40

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
