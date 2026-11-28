
import json

import pytest

from nova.application.command_service import (
    CommandService,
    AuditPersistenceError,
)
from nova.config import Settings
from nova.domain.schemas import (
    AutonomyMode,
    CommandRequest,
    ExecutionPlan,
    PlannedAction,
    RiskLevel,
)
from nova.infrastructure.audit import AuditRepository
from nova.infrastructure.model_router import HybridModelRouter


@pytest.mark.asyncio
async def test_mock_plan_is_audited(tmp_path):
    settings = Settings(
        model_provider="mock",
        database_path=str(tmp_path / "nova.sqlite3"),
    )

    audit = AuditRepository(settings.database_path)
    service = CommandService(HybridModelRouter(settings), audit)

    result = await service.handle(
        CommandRequest(
            command="Research AI agent frameworks",
            autonomy=AutonomyMode.mixed,
        ),
        "req-test",
    )

    assert result.provider == "mock"
    assert result.audit_id == 1
    assert result.request_id == "req-test"
    assert len(audit.recent()) == 1


class SensitiveTestRouter:
    provider_name = "mock"

    async def create_plan(self, command, context):
        return ExecutionPlan(
            objective="Research using api_key=objectiveSecret123",
            reasoning_summary="Prepare a safe research plan",
            actions=[
                PlannedAction(
                    title="Research frameworks",
                    description=(
                        "Use password=actionSecret123 "
                        "to access the resource"
                    ),
                    agent="research_agent",
                    risk=RiskLevel.low,
                )
            ],
            completion_criteria=[
                "Verify the research results"
            ],
        )


class SensitiveTestAudit(AuditRepository):
    def record(self, **kwargs):
        self.captured_policy_reasons = kwargs["policy_reasons"]
        return super().record(**kwargs)


@pytest.mark.asyncio
async def test_sensitive_data_is_redacted_before_audit(tmp_path):
    settings = Settings(
        model_provider="mock",
        database_path=str(tmp_path / "secure_audit.sqlite3"),
    )

    audit = SensitiveTestAudit(settings.database_path)
    service = CommandService(SensitiveTestRouter(), audit)

    command = (
        "Research AI frameworks using api_key=commandSecret123"
    )

    result = await service.handle(
        CommandRequest(
            command=command,
            autonomy=AutonomyMode.mixed,
        ),
        "req-security-test",
    )

    records = audit.recent(limit=1)
    assert len(records) == 1

    record = records[0]

    assert "commandSecret123" not in record["command_text"]
    assert "[REDACTED]" in record["command_text"]

    stored_plan = json.loads(record["plan_json"])

    assert "objectiveSecret123" not in record["plan_json"]
    assert "actionSecret123" not in record["plan_json"]

    assert (
        stored_plan["objective"]
        == "Research using api_key=[REDACTED]"
    )

    assert "objectiveSecret123" in result.plan.objective
    assert "actionSecret123" in result.plan.actions[0].description

    assert isinstance(audit.captured_policy_reasons, list)
    assert all(
        "[REDACTED]" in reason
        for reason in audit.captured_policy_reasons
        if "Secret" in reason
    )


class FailingAudit:
    def record(self, **kwargs):
        raise RuntimeError("Simulated database failure")


@pytest.mark.asyncio
async def test_audit_failure_prevents_successful_command_response():
    service = CommandService(
        SensitiveTestRouter(),
        FailingAudit(),
    )

    request = CommandRequest(
        command="Research AI agent frameworks",
        autonomy=AutonomyMode.mixed,
    )

    with pytest.raises(
        AuditPersistenceError,
        match="Failed to persist command audit record",
    ):
        await service.handle(request, "req-audit-failure")

