from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    openai_api_key: str
    zendesk_subdomain: str = "demo"
    zendesk_email: str = "demo@demo.com"
    zendesk_api_token: str = "demo"
    slack_bot_token: str = "demo"
    slack_escalation_channel: str = "#support-escalations"
    slack_signing_secret: str = ""
    confidence_threshold: float = 0.75
    hallucination_threshold: float = 0.80
    quality_threshold: float = 0.70
    chroma_persist_dir: str = "./data/chroma"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
