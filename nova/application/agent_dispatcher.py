
from nova.agents.registry import AgentNotFoundError, AgentRegistry
from nova.domain.agent_schemas import AgentResult, AgentTask
from nova.domain.schemas import ExecutionPlan


class AgentDispatchError(Exception):
    """Raised when a specialist agent fails or returns an invalid result."""


class AgentDispatcher:
    """Safely dispatch eligible planning tasks to registered agents."""

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    async def dispatch(
        self,
        plan: ExecutionPlan,
    ) -> list[AgentResult]:
        results: list[AgentResult] = []

        for action in plan.actions:
            if action.requires_approval:
                continue

            try:
                agent = self.registry.get(action.agent)
            except AgentNotFoundError:
                continue

            task = AgentTask(
                agent_id=action.agent,
                command=(
                    f"Objective: {plan.objective}\n"
                    f"Action: {action.title}\n"
                    f"Description: {action.description}"
                ),
            )

            try:
                result = await agent.execute(task)

                if not isinstance(result, AgentResult):
                    raise ValueError(
                        "Agent returned an invalid result type"
                    )

                if result.task_id != task.task_id:
                    raise ValueError(
                        "Agent result task ID does not match"
                    )

                if result.agent_id != agent.agent_id:
                    raise ValueError(
                        "Agent result identity does not match"
                    )

            except Exception as exc:
                raise AgentDispatchError(
                    f"Agent dispatch failed for: {action.agent}"
                ) from exc

            results.append(result)

        return results
