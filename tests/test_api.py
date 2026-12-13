
import pytest
import sqlite3
from nova.infrastructure.model_router import ModelProviderUnavailableError

from fastapi.testclient import TestClient

from nova.application.command_service import CommandService
from nova.domain.schemas import (
    ExecutionPlan,
    PlannedAction,
    RiskLevel,
)
from nova.infrastructure.audit import AuditRepository
from nova.interfaces.api.main import app
from nova.interfaces.api.dependencies import verify_api_key


class TestRouter:
    provider_name = "mock"

    async def create_plan(self, command, context):
        return ExecutionPlan(
            objective="Research AI agent frameworks",
            reasoning_summary="Prepare a research plan",
            actions=[
                PlannedAction(
                    title="Research frameworks",
                    description="Collect framework information",
                    agent="research_agent",
                    risk=RiskLevel.low,
                )
            ],
        )


class SecretFailingRouter:
    provider_name = "mock"

    async def create_plan(self, command, context):
        raise RuntimeError(
            "Internal credential leaked: NOVA_SECRET_TEST_987"
        )

class TimeoutRouter:
    provider_name = "mock"

    async def create_plan(self, command, context):
        raise TimeoutError("Provider request timed out")

class UnavailableRouter:
    provider_name = "mock"

    async def create_plan(self, command, context):
        raise ModelProviderUnavailableError(
            "Internal provider failure details"
        )



class FailingAudit:
    def record(self, **kwargs):
        raise RuntimeError("Simulated SQLite database failure")


class FailingReadAudit:
    def recent(self, limit=20):
        raise sqlite3.OperationalError(
            "Simulated database unavailable"
        )


@pytest.fixture
def api_client(tmp_path):
    app.dependency_overrides[verify_api_key] = lambda: True

    try:
        with TestClient(app) as client:
            database_path = tmp_path / "api_audit.sqlite3"
            audit = AuditRepository(str(database_path))

            app.state.audit = audit
            app.state.command_service = CommandService(
                TestRouter(),
                audit,
            )

            yield client

    finally:
        app.dependency_overrides.clear()


def test_audit_failure_returns_http_503(api_client):
    app.state.command_service = CommandService(
        TestRouter(),
        FailingAudit(),
    )

    response = api_client.post(
        "/api/v1/commands",
        json={
            "command": "Research AI agent frameworks",
            "autonomy": "mixed",
            "context": {},
        },
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Command could not be safely recorded. "
            "Please retry later."
        )
    }

    assert "SQLite" not in response.text
    assert "database failure" not in response.text


def test_audit_endpoint_does_not_expose_sensitive_fields(
    api_client,
):
    app.state.audit.record(
        command_id="cmd-security-001",
        request_id="req-security-001",
        command_text="Sensitive user command",
        provider="mock",
        status="planned",
        plan={
            "objective": "Sensitive internal plan",
        },
        policy_reasons=["Internal policy information"],
    )

    response = api_client.get("/api/v1/audit")

    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) == 1

    record = data["items"][0]

    assert record["command_id"] == "cmd-security-001"
    assert record["request_id"] == "req-security-001"
    assert record["provider"] == "mock"
    assert record["status"] == "planned"

    assert "command_text" not in record
    assert "plan_json" not in record
    assert "policy_reasons_json" not in record


def test_audit_retrieval_failure_returns_http_503(api_client):
    app.state.audit = FailingReadAudit()

    response = api_client.get("/api/v1/audit")

    assert response.status_code == 503

    assert response.json() == {
        "detail": "Audit records are temporarily unavailable."
    }

    assert "Simulated database unavailable" not in response.text


def test_planning_exception_does_not_leak_internal_details(
    api_client,
):
    app.state.command_service = CommandService(
        SecretFailingRouter(),
        app.state.audit,
    )

    response = api_client.post(
        "/api/v1/commands",
        json={
            "command": "Research AI agent frameworks",
            "autonomy": "mixed",
            "context": {},
        },
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Request could not be processed. "
            "Please review it and retry."
        )
    }

    assert "NOVA_SECRET_TEST_987" not in response.text
    assert "Internal credential leaked" not in response.text


def test_oversized_request_body_returns_http_413(api_client):
    oversized_command = "x" * (1024 * 1024)

    response = api_client.post(
        "/api/v1/commands",
        json={
            "command": oversized_command,
            "autonomy": "mixed",
            "context": {},
        },
    )

    assert response.status_code == 413

    assert response.json() == {
        "detail": "Request body exceeds the 1 MiB limit."
    }

    assert response.headers.get("X-Request-ID")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"




def test_model_provider_timeout_returns_http_504(api_client):
    app.state.command_service = CommandService(
        TimeoutRouter(),
        app.state.audit,
    )

    response = api_client.post(
        "/api/v1/commands",
        json={
            "command": "Research AI agent frameworks",
            "autonomy": "mixed",
            "context": {},
        },
    )

    assert response.status_code == 504

    assert response.json() == {
        "detail": "Model provider timed out. Please retry later."
    }


def test_model_provider_unavailable_returns_http_503(api_client):
    app.state.command_service = CommandService(
        UnavailableRouter(),
        app.state.audit,
    )

    response = api_client.post(
        "/api/v1/commands",
        json={
            "command": "Research AI agent frameworks",
            "autonomy": "mixed",
            "context": {},
        },
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Model provider is temporarily unavailable. "
            "Please retry later."
        )
    }

    assert "Internal provider failure details" not in response.text