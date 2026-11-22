from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4
from pydantic import BaseModel, ConfigDict, Field

class AutonomyMode(str, Enum):
    supervised = "supervised"
    mixed = "mixed"
    autonomous = "autonomous"

class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class CommandRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    command: str = Field(min_length=3, max_length=5000)
    autonomy: AutonomyMode = AutonomyMode.mixed
    context: dict[str, Any] = Field(default_factory=dict)

class PlannedAction(BaseModel):
    action_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=1500)
    agent: str = "personal_agent"
    risk: RiskLevel = RiskLevel.low
    requires_approval: bool = False
    status: str = "proposed"

class ExecutionPlan(BaseModel):
    objective: str = Field(min_length=2, max_length=2000)
    reasoning_summary: str = Field(max_length=2000)
    actions: list[PlannedAction] = Field(min_length=1, max_length=20)
    completion_criteria: list[str] = Field(default_factory=list, max_length=20)

class CommandResponse(BaseModel):
    command_id: str
    request_id: str
    status: str
    provider: str
    plan: ExecutionPlan
    approval_required: bool
    policy_reasons: list[str]
    audit_id: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
