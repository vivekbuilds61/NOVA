import pytest
from nova.application.command_service import CommandService
from nova.config import Settings
from nova.domain.schemas import AutonomyMode, CommandRequest
from nova.infrastructure.audit import AuditRepository
from nova.infrastructure.model_router import HybridModelRouter

@pytest.mark.asyncio
async def test_mock_plan_is_audited(tmp_path):
    settings = Settings(model_provider="mock", database_path=str(tmp_path / "nova.sqlite3"))
    audit = AuditRepository(settings.database_path)
    service = CommandService(HybridModelRouter(settings), audit)
    result = await service.handle(CommandRequest(command="Research AI agent frameworks", autonomy=AutonomyMode.mixed), "req-test")
    assert result.provider == "mock" and result.audit_id == 1
    assert result.request_id == "req-test" and len(audit.recent()) == 1
