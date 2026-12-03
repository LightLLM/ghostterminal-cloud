"""Application configuration via environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "GhostTerminal"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "sqlite+aiosqlite:///./ghostterminal.db"

    # Fixtures
    fixtures_path: str = str(Path(__file__).parent.parent / "fixtures")

    # Security
    allowed_mutation_ids: list[str] = [
        "M001", "M002", "M003", "M004", "M005", "M006", "M007"
    ]

    # Verification
    max_scenario_operations: int = 500
    verification_timeout_seconds: int = 60
    hypothesis_max_examples: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
