
from nova.agents.base import BaseAgent


class AgentAlreadyRegisteredError(Exception):
    """Raised when an agent ID is already registered."""


class AgentNotFoundError(Exception):
    """Raised when an agent ID cannot be found."""


class AgentRegistry:
    """Central registry for NOVA specialist agents."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        if not isinstance(agent, BaseAgent):
            raise TypeError(
                "Only BaseAgent implementations can be registered"
            )

        agent_id = agent.agent_id

        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("Agent ID must be a non-empty string")

        if agent_id in self._agents:
            raise AgentAlreadyRegisteredError(
                f"Agent already registered: {agent_id}"
            )

        self._agents[agent_id] = agent

    def get(self, agent_id: str) -> BaseAgent:
        try:
            return self._agents[agent_id]
        except KeyError as exc:
            raise AgentNotFoundError(
                f"Agent not found: {agent_id}"
            ) from exc

    def list_agent_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._agents))
