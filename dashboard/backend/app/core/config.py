"""Application configuration for PharmaSort v3.0 backend."""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _load_or_create_jwt_secret() -> str:
    secret_file = PROJECT_ROOT / "data" / ".jwt_secret"
    secret_file.parent.mkdir(parents=True, exist_ok=True)
    if secret_file.exists():
        stored = secret_file.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored
    generated = secrets.token_urlsafe(32)
    secret_file.write_text(generated, encoding="utf-8")
    return generated


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or defaults."""

    model_config = SettingsConfigDict(
        env_prefix="PHARMASORT_",
        env_file=str(PROJECT_ROOT / ".env"),
        extra="ignore",
    )

    app_name: str = "PharmaSort v3.0 Command Center"
    app_version: str = "3.0.0"
    environment: Literal["development", "production", "test"] = "development"

    # Storage paths
    data_dir: Path = PROJECT_ROOT / "data"
    db_path: Path = PROJECT_ROOT / "data" / "pharmasort.db"
    captures_dir: Path = PROJECT_ROOT / "data" / "captures"
    frontend_dist_dir: Path = PROJECT_ROOT / "frontend" / "dist"

    # Security & RBAC
    jwt_secret_key: str = Field(default_factory=_load_or_create_jwt_secret)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    # Machine-to-machine API key for Team 1 (AI) & Team 2 (Cameras) local RPi ingestion
    edge_ingest_api_key: str = "pharmasort-local-edge-key"

    # Pharmaceutical Fail-Safe & Hardware defaults
    default_confidence_threshold: float = 70.0
    near_expiry_warning_days: int = 60
    arduino_serial_port: str = "/dev/ttyACM0"
    arduino_baud_rate: int = 115200
    hardware_mode: Literal["simulator", "serial"] = "simulator"

    # Default local users seeded only on fresh database initialization
    seed_admin_username: str = "admin"
    seed_admin_password: str = "Admin@2026"
    seed_pharmacist_username: str = "pharmacist"
    seed_pharmacist_password: str = "Pharma@2026"


settings = Settings()
