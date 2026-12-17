
from abc import ABC, abstractmethod

from nova.domain.agent_schemas import AgentResult, AgentTask


class BaseAgent(ABC):
    """Abstract contract for all NOVA specialist agents."""

    @property
    @abstractmethod
    def agent_id(self) -> str:
        """Return the unique identifier of this agent."""
        raise NotImplementedError

    @abstractmethod
    async def execute(self, task: AgentTask) -> AgentResult:
        """Process a task and return a structured result."""
        raise NotImplementedError
