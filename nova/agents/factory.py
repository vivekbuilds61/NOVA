
from nova.agents.registry import AgentRegistry
from nova.agents.research import ResearchAgent


def create_agent_registry() -> AgentRegistry:
    """Create and populate NOVA's specialist agent registry."""

    registry = AgentRegistry()
    registry.register(ResearchAgent())

    return registry
