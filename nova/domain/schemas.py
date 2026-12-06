import json
import math
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class AutonomyMode(str, Enum):
    supervised = "supervised"
    mixed = "mixed"
    autonomous = "autonomous"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


def validate_context_value(value: Any, depth: int = 1) -> None:
    """Validate JSON-compatible context values and limit nesting."""

    if depth > 8:
        raise ValueError(
            "Context nesting exceeds the maximum depth of 8"
        )

    if value is None or isinstance(value, (str, bool, int)):
        return

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Context contains an invalid number")
        return

    if isinstance(value, list):
        for item in value:
            validate_context_value(item, depth + 1)
        return

    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(
                    "Context dictionary keys must be strings"
                )

            validate_context_value(item, depth + 1)
        return

    raise ValueError(
        "Context must contain only JSON-compatible values"
    )


class CommandRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    command: str = Field(
        min_length=3,
        max_length=5000,
    )

    autonomy: AutonomyMode = AutonomyMode.mixed

    context: dict[str, Any] = Field(
        default_factory=dict,
    )

    @field_validator("context")
    @classmethod
    def validate_context(
        cls,
        value: dict[str, Any],
    ) -> dict[str, Any]:
        validate_context_value(value)

        try:
            serialized = json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "Context must contain valid JSON-compatible data"
            ) from exc

        context_size = len(serialized.encode("utf-8"))

        if context_size > 32 * 1024:
            raise ValueError(
                "Context exceeds the maximum size of 32 KB"
            )

        return value


class PlannedAction(BaseModel):
    action_id: str = Field(
        default_factory=lambda: str(uuid4()),
    )

    title: str = Field(
        min_length=2,
        max_length=160,
    )

    description: str = Field(
        min_length=2,
        max_length=1500,
    )

    agent: str = "personal_agent"

    risk: RiskLevel = RiskLevel.low

    requires_approval: bool = False

    status: str = "proposed"


class ExecutionPlan(BaseModel):
    objective: str = Field(
        min_length=2,
        max_length=2000,
    )

    reasoning_summary: str = Field(
        max_length=2000,
    )

    actions: list[PlannedAction] = Field(
        min_length=1,
        max_length=20,
    )

    completion_criteria: list[str] = Field(
        default_factory=list,
        max_length=20,
    )


class CommandResponse(BaseModel):
    command_id: str

    request_id: str

    status: str

    provider: str

    plan: ExecutionPlan

    approval_required: bool

    policy_reasons: list[str]

    audit_id: int

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
