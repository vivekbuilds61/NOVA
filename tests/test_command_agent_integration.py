
import pytest

from nova.application.command_service import CommandService
from nova.domain.agent_schemas import AgentResult
from nova.domain.schemas import (
    AutonomyMode,
    CommandRequest,
    ExecutionPlan,
    PlannedAction,
    RiskLevel,
)


class FakeRouter:
    provider_name = "mock"

    def __init__(self, plan):
        self.plan = plan

    async def create_plan(self, command, context):
        return self.plan


class FakeAudit:
    def record(self, **kwargs):
        return 1


class FakeDispatcher:
    def __init__(self, results=None, error=None):
        self.results = results or []
        self.error = error
        self.called = False
        self.received_plan = None

    async def dispatch(self, plan):
        self.called = True
        self.received_plan = plan

        if self.error:
            raise self.error

        return self.results


def create_plan(agent="research_agent", risk=RiskLevel.low):
    return ExecutionPlan(
        objective="Research AI frameworks",
        reasoning_summary="Prepare research",
        actions=[
            PlannedAction(
                title="Research frameworks",
                description="Prepare a research brief",
                agent=agent,
                risk=risk,
            )
        ],
    )


@pytest.mark.asyncio
async def test_command_service_dispatches_after_policy_evaluation():
    plan = create_plan()

    dispatcher = FakeDispatcher(
        results=[
            AgentResult(
                task_id="task-123",
                agent_id="research_agent",
                output="Research brief prepared",
            )
        ]
    )

    service = CommandService(
        FakeRouter(plan),
        FakeAudit(),
        dispatcher=dispatcher,
    )

    request = CommandRequest(
        command="Research AI frameworks",
        autonomy=AutonomyMode.autonomous,
    )

    response = await service.handle(request, "request-123")

    assert dispatcher.called is True
    assert dispatcher.received_plan is response.plan
    assert response.status == "planned"
    assert response.approval_required is False


@pytest.mark.asyncio
async def test_command_service_does_not_dispatch_approval_required_action():
    plan = create_plan(risk=RiskLevel.high)
    dispatcher = FakeDispatcher()

    service = CommandService(
        FakeRouter(plan),
        FakeAudit(),
        dispatcher=dispatcher,
    )

    request = CommandRequest(
        command="Research AI frameworks",
        autonomy=AutonomyMode.autonomous,
    )

    response = await service.handle(request, "request-123")

    assert dispatcher.called is True
    assert response.approval_required is True
    assert response.status == "awaiting_approval"


@pytest.mark.asyncio
async def test_command_service_supports_existing_two_argument_constructor():
    service = CommandService(
        FakeRouter(create_plan()),
        FakeAudit(),
    )

    request = CommandRequest(
        command="Research AI frameworks",
        autonomy=AutonomyMode.autonomous,
    )

    response = await service.handle(request, "request-123")

    assert response.status == "planned"
    assert response.approval_required is False


@pytest.mark.asyncio
async def test_command_service_propagates_dispatch_failure():
    plan = create_plan()

    dispatcher = FakeDispatcher(
        error=RuntimeError("Internal dispatcher failure")
    )

    service = CommandService(
        FakeRouter(plan),
        FakeAudit(),
        dispatcher=dispatcher,
    )

    request = CommandRequest(
        command="Research AI frameworks",
        autonomy=AutonomyMode.autonomous,
    )

    with pytest.raises(RuntimeError):
        await service.handle(request, "request-123")
