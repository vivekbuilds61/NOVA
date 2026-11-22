from nova.domain.schemas import AutonomyMode, ExecutionPlan, RiskLevel
SIDE_EFFECTS = {"send", "submit", "apply", "purchase", "buy", "delete", "remove", "publish", "post", "transfer", "pay", "invite", "message", "modify", "install", "execute command"}
SENSITIVE_AGENTS = {"email_agent", "calendar_agent", "computer_agent", "career_agent"}
ALLOWED_AGENTS = {"personal_agent", "research_agent", "career_agent", "email_agent", "calendar_agent", "computer_agent", "coding_agent", "voice_agent", "memory_agent"}

def evaluate_plan(plan: ExecutionPlan, autonomy: AutonomyMode):
    reasons = []
    for action in plan.actions:
        if action.agent not in ALLOWED_AGENTS:
            action.agent = "personal_agent"
            action.risk = RiskLevel.high
            action.requires_approval = True
            reasons.append(f"Unknown agent downgraded and flagged: {action.title}")
        text = f"{action.title} {action.description}".lower()
        sensitive = action.agent in SENSITIVE_AGENTS or action.risk in {RiskLevel.high, RiskLevel.critical} or any(term in text for term in SIDE_EFFECTS)
        if sensitive or autonomy == AutonomyMode.supervised:
            action.requires_approval = True
            if sensitive and action.risk == RiskLevel.low:
                action.risk = RiskLevel.high
            reasons.append(f"Approval required for: {action.title}")
        else:
            action.requires_approval = False
    reasons.append("Phase 1 is planning-only; no tool actions are executed.")
    return plan, reasons
