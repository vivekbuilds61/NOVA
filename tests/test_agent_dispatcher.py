
import pytest

from nova.agents.base import BaseAgent
from nova.agents.factory import create_agent_registry
from nova.agents.registry import AgentRegistry
from nova.agents.research import ResearchAgent
from nova.application.agent_dispatcher import (
    AgentDispatcher,
    AgentDispatchError,
)
from nova.domain.agent_schemas import AgentResult, AgentTask
from nova.domain.schemas import (
    ExecutionPlan,
    PlannedAction,
    RiskLevel,
)


def create_research_plan(requires_approval=False):
    return ExecutionPlan(
        objective="Research AI agent frameworks",
        reasoning_summary="Prepare a research task",
        actions=[
            PlannedAction(
                title="Research frameworks",
                description="Prepare a research brief",
                agent="research_agent",
                risk=RiskLevel.low,
                requires_approval=requires_approval,
            )
        ],
    )


class FailingAgent(BaseAgent):
    @property
    def agent_id(self) -> str:
        return "failing_agent"

    async def execute(self, task: AgentTask) -> AgentResult:
        raise RuntimeError("Internal agent failure")


class MalformedAgent(BaseAgent):
    @property
    def agent_id(self) -> str:
        return "malformed_agent"

    async def execute(self, task: AgentTask) -> AgentResult:
        return AgentResult(
            task_id="different-task-id",
            agent_id=self.agent_id,
            output="Invalid task identity",
        )


@pytest.mark.asyncio
async def test_dispatcher_dispatches_research_task():
    registry = create_agent_registry()
    dispatcher = AgentDispatcher(registry)

    results = await dispatcher.dispatch(
        create_research_plan()
    )

    assert len(results) == 1
    assert results[0].agent_id == "research_agent"
    assert "Planning only" in results[0].output


@pytest.mark.asyncio
async def test_dispatcher_skips_actions_requiring_approval():
    registry = create_agent_registry()
    dispatcher = AgentDispatcher(registry)

    results = await dispatcher.dispatch(
        create_research_plan(requires_approval=True)
    )

    assert results == []


@pytest.mark.asyncio
async def test_dispatcher_skips_unregistered_agents():
    registry = create_agent_registry()
    dispatcher = AgentDispatcher(registry)

    plan = create_research_plan()
    plan.actions[0].agent = "career_agent"

    results = await dispatcher.dispatch(plan)

    assert results == []


@pytest.mark.asyncio
async def test_dispatcher_wraps_agent_execution_failure():
    registry = AgentRegistry()
    registry.register(FailingAgent())

    dispatcher = AgentDispatcher(registry)

    plan = create_research_plan()
    plan.actions[0].agent = "failing_agent"

    with pytest.raises(AgentDispatchError):
        await dispatcher.dispatch(plan)


@pytest.mark.asyncio
async def test_dispatcher_rejects_malformed_agent_result():
    registry = AgentRegistry()
    registry.register(MalformedAgent())

    dispatcher = AgentDispatcher(registry)

    plan = create_research_plan()
    plan.actions[0].agent = "malformed_agent"

    with pytest.raises(AgentDispatchError):
        await dispatcher.dispatch(plan)


@pytest.mark.asyncio
async def test_dispatcher_does_not_return_partial_results():
    registry = AgentRegistry()
    registry.register(ResearchAgent())
    registry.register(FailingAgent())

    dispatcher = AgentDispatcher(registry)

    plan = create_research_plan()

    plan.actions.append(
        PlannedAction(
            title="Second task",
            description="Test failure after first task",
            agent="failing_agent",
            risk=RiskLevel.low,
        )
    )

    with pytest.raises(AgentDispatchError):
        await dispatcher.dispatch(plan)
