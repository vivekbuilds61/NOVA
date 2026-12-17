from nova.agents.factory import create_agent_registry
from nova.agents.research import ResearchAgent


def test_factory_registers_research_agent():
    registry = create_agent_registry()

    agent = registry.get("research_agent")

    assert isinstance(agent, ResearchAgent)


def test_factory_returns_registered_agent_ids():
    registry = create_agent_registry()

    assert registry.list_agent_ids() == ("research_agent",)