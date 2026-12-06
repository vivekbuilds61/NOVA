
import pytest
from pydantic import ValidationError

from nova.domain.schemas import CommandRequest


def test_command_request_accepts_valid_context():
    request = CommandRequest(
        command="Summarize my project",
        context={
            "project": "NOVA",
            "phase": 1,
            "enabled": True,
        },
    )

    assert request.context["project"] == "NOVA"


def test_command_request_rejects_context_larger_than_32_kb():
    large_context = {"data": "x" * (32 * 1024 + 1)}

    with pytest.raises(ValidationError):
        CommandRequest(
            command="Summarize my project",
            context=large_context,
        )


def test_command_request_rejects_context_nested_beyond_8_levels():
    nested_context = {"value": "end"}

    for _ in range(8):
        nested_context = {"child": nested_context}

    with pytest.raises(ValidationError):
        CommandRequest(
            command="Summarize my project",
            context=nested_context,
        )


def test_command_request_rejects_non_json_context_values():
    with pytest.raises(ValidationError):
        CommandRequest(
            command="Summarize my project",
            context={"invalid_value": {1, 2, 3}},
        )
