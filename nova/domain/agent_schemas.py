
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class AgentTask(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    task_id: str = Field(
        default_factory=lambda: str(uuid4()),
    )

    agent_id: str = Field(
        min_length=2,
        max_length=100,
    )

    command: str = Field(
        min_length=1,
        max_length=5000,
    )


class AgentResult(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    task_id: str = Field(
        min_length=1,
        max_length=100,
    )

    agent_id: str = Field(
        min_length=2,
        max_length=100,
    )

    output: str = Field(
        min_length=1,
        max_length=10000,
    )
