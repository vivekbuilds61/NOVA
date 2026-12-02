
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import nova.interfaces.api.dependencies as auth
import nova.interfaces.api.main as main


@pytest.fixture
def client(monkeypatch, tmp_path):
    # Ensure the tests use a temporary database.
    monkeypatch.setattr(
        main.settings,
        "database_path",
        str(tmp_path / "test_audit.db"),
    )

    # Configure authentication with a valid API key.
    test_settings = SimpleNamespace(
        env="development",
        api_key="route-test-secret-key",
        allow_unauthenticated_development=False,
    )

    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: test_settings,
    )

    main.app.dependency_overrides.clear()

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_commands_route_requires_authentication(client):
    response = client.post(
        "/api/v1/commands",
        json={"command": "Test NOVA"},
    )

    assert response.status_code == 401


def test_audit_route_requires_authentication(client):
    response = client.get("/api/v1/audit")

    assert response.status_code == 401


def test_health_route_is_public(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
