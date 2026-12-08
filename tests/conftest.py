import os

import pytest
from fastapi.testclient import TestClient

os.environ["TOPOLOGY_API_TOKEN"] = "test-api-token"
os.environ["TOPOLOGY_CURSOR_SECRET"] = "test-cursor-secret"

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers():
    return {"X-API-Key": "test-api-token"}
