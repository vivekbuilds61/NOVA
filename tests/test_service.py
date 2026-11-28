
import json

import pytest

from nova.application.command_service import CommandService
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
        # Capture the policy reasons for this test.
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

    # Verify original command was redacted in SQLite.
    assert "commandSecret123" not in record["command_text"]
    assert "[REDACTED]" in record["command_text"]

    # Verify the generated plan was redacted in SQLite.
    stored_plan = json.loads(record["plan_json"])

    assert "objectiveSecret123" not in record["plan_json"]
    assert "actionSecret123" not in record["plan_json"]

    assert (
        stored_plan["objective"]
        == "Research using api_key=[REDACTED]"
    )

    # Verify the original response plan remains unchanged.
    assert "objectiveSecret123" in result.plan.objective
    assert "actionSecret123" in result.plan.actions[0].description

    # Verify policy reasons were passed through the sanitizer.
    assert isinstance(audit.captured_policy_reasons, list)
    assert all(
        "[REDACTED]" in reason
        for reason in audit.captured_policy_reasons
        if "Secret" in reason
    )
