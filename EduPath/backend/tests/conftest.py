import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import settings
from app.database import mongodb
from app.database.mongodb import reset_memory_db
from app.main import app


@pytest.fixture
def client(monkeypatch):
    # TestClient tests must not write fixtures to a developer's configured MongoDB.
    monkeypatch.setattr(settings, "mongodb_uri", "")
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "llm_provider", "disabled")
    monkeypatch.setattr(settings, "llm_api_key", SecretStr(""))
    mongodb.client = None
    mongodb.database = None
    reset_memory_db()
    with TestClient(app) as test_client:
        yield test_client
    reset_memory_db()
