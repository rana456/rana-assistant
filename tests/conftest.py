"""Shared fixtures. Tests never call Bedrock and never touch your real assistant.db."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import config  # noqa: E402


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point every test at a fresh SQLite file."""
    path = tmp_path / "test.db"
    monkeypatch.setattr(config, "DB_PATH", str(path))
    return path
