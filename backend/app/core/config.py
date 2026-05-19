"""
FAILSAFE Backend — Configuration
==================================
App settings loaded from environment variables.
"""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


# Resolve project root (backend/) regardless of cwd
_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
_PROJECT_DIR = os.path.abspath(os.path.join(_BACKEND_DIR, '..'))


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./failsafe.db"

    # JWT
    SECRET_KEY: str = "failsafe-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ML Model — resolved relative to project root
    ML_MODEL_PATH: str = os.path.join(_PROJECT_DIR, 'ml', 'models')
    ML_SRC_PATH: str = os.path.join(_PROJECT_DIR, 'ml', 'src')

    # App
    APP_NAME: str = "FAILSAFE"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
