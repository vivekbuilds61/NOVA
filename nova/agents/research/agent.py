
from nova.agents.base import BaseAgent
from nova.domain.agent_schemas import AgentResult, AgentTask


class ResearchAgent(BaseAgent):
    """Planning-only research specialist for NOVA."""

    @property
    def agent_id(self) -> str:
        return "research_agent"

    async def execute(self, task: AgentTask) -> AgentResult:
        if task.agent_id != self.agent_id:
            raise ValueError(
                "Task is not assigned to the research agent"
            )

        command = task.command.strip()

        if not command:
            raise ValueError("Research command cannot be empty")

        output = (
            "Research task brief\n"
            f"Objective: {command}\n\n"
            "Suggested research steps:\n"
            "1. Identify the key questions and scope.\n"
            "2. Identify reliable and relevant information sources.\n"
            "3. Collect evidence for each key question.\n"
            "4. Cross-check important claims against multiple sources.\n"
            "5. Summarize findings, limitations, and source references.\n\n"
            "Status: Planning only. No external research or "
            "fact verification has been performed."
        )

        return AgentResult(
            task_id=task.task_id,
            agent_id=self.agent_id,
            output=output,
        )
