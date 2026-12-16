"""Pytest fixtures isolating SQLite DB and captures directory per test session/function."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.database import init_db
from app.main import create_app


@pytest.fixture()
def test_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_pharmasort.db"
    captures_dir = tmp_path / "captures"
    captures_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "db_path", db_file)
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "captures_dir", captures_dir)
    monkeypatch.setattr(settings, "environment", "test")

    init_db(db_file)
    app = create_app()
    with TestClient(app) as client:
        yield client
