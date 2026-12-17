
import pytest

from nova.agents.research.agent import ResearchAgent
from nova.domain.agent_schemas import AgentResult, AgentTask


@pytest.mark.asyncio
async def test_research_agent_returns_structured_result():
    agent = ResearchAgent()

    task = AgentTask(
        agent_id="research_agent",
        command="Research current AI agent frameworks",
    )

    result = await agent.execute(task)

    assert isinstance(result, AgentResult)
    assert result.task_id == task.task_id
    assert result.agent_id == "research_agent"
    assert "Research current AI agent frameworks" in result.output


@pytest.mark.asyncio
async def test_research_agent_rejects_wrong_agent_id():
    agent = ResearchAgent()

    task = AgentTask(
        agent_id="career_agent",
        command="Research AI career opportunities",
    )

    with pytest.raises(ValueError):
        await agent.execute(task)


@pytest.mark.asyncio
async def test_research_agent_does_not_claim_external_research():
    agent = ResearchAgent()

    task = AgentTask(
        agent_id="research_agent",
        command="Research machine learning trends",
    )

    result = await agent.execute(task)

    assert "Planning only" in result.output
    assert "No external research" in result.output
