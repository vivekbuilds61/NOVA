from nova.application.policy import evaluate_plan
from nova.domain.schemas import AutonomyMode, ExecutionPlan, PlannedAction, RiskLevel

def make(agent="research_agent", title="Research topic", desc="Compare public sources"):
    return ExecutionPlan(objective="Test objective", reasoning_summary="Test", actions=[PlannedAction(title=title, description=desc, agent=agent)])

def test_research_mixed_can_be_auto_eligible():
    plan, _ = evaluate_plan(make(), AutonomyMode.mixed)
    assert not plan.actions[0].requires_approval

def test_email_requires_approval():
    plan, _ = evaluate_plan(make(agent="email_agent"), AutonomyMode.mixed)
    assert plan.actions[0].requires_approval

def test_side_effect_requires_approval_even_autonomous():
    plan, _ = evaluate_plan(make(title="Send email", desc="Send reply"), AutonomyMode.autonomous)
    assert plan.actions[0].requires_approval and plan.actions[0].risk == RiskLevel.high

def test_supervised_requires_approval():
    plan, _ = evaluate_plan(make(), AutonomyMode.supervised)
    assert plan.actions[0].requires_approval

def test_unknown_agent_is_downgraded():
    plan, _ = evaluate_plan(make(agent="unknown_agent"), AutonomyMode.mixed)
    assert plan.actions[0].agent == "personal_agent" and plan.actions[0].requires_approval
