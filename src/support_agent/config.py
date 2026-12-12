from pydantic_settings import BaseSettings, SettingsConfigDict
import os
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    dsn: str
    llm_model: str = "llama3.2:3b"
    judge_model: str = "qwen2.5:7b"


settings = Settings() 