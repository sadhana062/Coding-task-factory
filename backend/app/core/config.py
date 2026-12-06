from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "CODING TASK FACTORY"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'storage' / 'coding_task_factory.db').as_posix()}"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # AI Integration (Provider-independent; defaults to deterministic template fallback)
    AI_PROVIDER: str = "template"
    AI_MODEL: str = "gpt-4o-mini"
    AI_API_KEY: str = ""
    AI_BASE_URL: str = ""

    # Security and Upload Limits
    MAX_UPLOAD_SIZE_MB: int = 50
    GIT_CLONE_TIMEOUT_SECONDS: int = 60

    # Docker Isolated Execution
    DOCKER_TIMEOUT_SECONDS: int = 120
    DOCKER_MEMORY_LIMIT: str = "512m"
    DOCKER_CPU_LIMIT: float = 1.0
    DOCKER_NETWORK_DISABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_dir(self) -> Path:
        p = PROJECT_ROOT / "storage"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def repositories_dir(self) -> Path:
        p = self.storage_dir / "repositories"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def sample_repo_dir(self) -> Path:
        p = self.storage_dir / "sample_repo"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def generated_tasks_dir(self) -> Path:
        p = PROJECT_ROOT / "generated_tasks"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def reports_dir(self) -> Path:
        p = PROJECT_ROOT / "reports"
        p.mkdir(parents=True, exist_ok=True)
        return p

    def masked_api_key(self) -> str:
        key = (self.AI_API_KEY or "").strip()
        if not key:
            return ""
        if len(key) <= 8:
            return "*" * len(key)
        return f"{key[:4]}{'*' * (len(key) - 8)}{key[-4:]}"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
