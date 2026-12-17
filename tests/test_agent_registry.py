
import pytest

from nova.agents.base import BaseAgent
from nova.agents.registry import (
    AgentAlreadyRegisteredError,
    AgentNotFoundError,
    AgentRegistry,
)
from nova.domain.agent_schemas import AgentResult, AgentTask


class FakeResearchAgent(BaseAgent):
    @property
    def agent_id(self) -> str:
        return "research_agent"

    async def execute(self, task: AgentTask) -> AgentResult:
        return AgentResult(
            task_id=task.task_id,
            agent_id=self.agent_id,
            output="Research completed",
        )


def test_register_and_retrieve_agent():
    registry = AgentRegistry()
    agent = FakeResearchAgent()

    registry.register(agent)

    retrieved = registry.get("research_agent")

    assert retrieved is agent
    assert retrieved.agent_id == "research_agent"


def test_duplicate_agent_registration_is_rejected():
    registry = AgentRegistry()

    registry.register(FakeResearchAgent())

    with pytest.raises(AgentAlreadyRegisteredError):
        registry.register(FakeResearchAgent())


def test_unknown_agent_lookup_is_rejected():
    registry = AgentRegistry()

    with pytest.raises(AgentNotFoundError):
        registry.get("unknown_agent")


def test_registered_agent_ids_are_sorted():
    registry = AgentRegistry()

    registry.register(FakeResearchAgent())

    assert registry.list_agent_ids() == ("research_agent",)


def test_invalid_agent_registration_is_rejected():
    registry = AgentRegistry()

    with pytest.raises(TypeError):
        registry.register(object())


def test_agent_task_has_unique_task_ids():
    first = AgentTask(
        agent_id="research_agent",
        command="Research AI agent frameworks",
    )

    second = AgentTask(
        agent_id="research_agent",
        command="Research machine learning frameworks",
    )

    assert first.task_id != second.task_id


def test_agent_result_contains_task_and_agent_identity():
    result = AgentResult(
        task_id="task-001",
        agent_id="research_agent",
        output="Research completed",
    )

    assert result.task_id == "task-001"
    assert result.agent_id == "research_agent"
    assert result.output == "Research completed"


def test_agent_task_rejects_empty_command():
    with pytest.raises(ValueError):
        AgentTask(
            agent_id="research_agent",
            command="",
        )
