import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    PROJECT_NAME: str = "Supply Chain Disruption Response Agent"
    VERSION: str = "1.3.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Server settings
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    # Database
    DATABASE_URL: str = "sqlite:///./backend/data/app.db"

    # Security
    JWT_SECRET_KEY: str = "default_secret_key_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # RAG & ChromaDB
    EMBEDDING_PROVIDER: str = "local"  # "local" (sentence-transformers projection) or "gemini"
    EMBEDDING_MODEL_NAME: str = "gemini-embedding-001"
    CHROMA_PERSIST_DIRECTORY: str = "./backend/data/chroma_db"
    TOP_K_CHUNKS: int = 3
    CHUNK_SIZE: int = 700
    CHUNK_OVERLAP: int = 80

    # LLM Provider
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL_NAME: str = "gemini-2.5-flash"
    LLM_API_KEY: str = ""

    # Performance
    MAX_LATENCY_SECONDS: int = 60


settings = Settings()
