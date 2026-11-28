import pytest

import pytest

from nova.application.redaction import (
    redact_sensitive_text,
    redact_sensitive_data,
)

from nova.application.redaction import redact_sensitive_text


@pytest.mark.parametrize(
    "text, secret",
    [
        ("api_key=supersecret123", "supersecret123"),
        ("password=myPassword123", "myPassword123"),
        ("access_token=abc123xyz", "abc123xyz"),
        ("refresh_token=refresh123", "refresh123"),
        ("Bearer abc.def.ghi", "abc.def.ghi"),
        ("sk-abcdefghijklmnop", "sk-abcdefghijklmnop"),
        ("NOVA_OPENAI_API_KEY=secretvalue123", "secretvalue123"),
    ],
)
def test_sensitive_values_are_redacted(text, secret):
    output = redact_sensitive_text(text)
    assert secret not in output
    assert "REDACTED" in output


def test_normal_text_remains_unchanged():
    text = "Hello, NOVA. Please prepare my daily schedule."
    assert redact_sensitive_text(text) == text


def test_multiple_secrets_are_redacted():
    text = "api_key=key123 password=pass123"
    output = redact_sensitive_text(text)

    assert "key123" not in output
    assert "pass123" not in output

def test_nested_sensitive_fields_are_redacted():
    data = {
        "objective": "Prepare a report",
        "credentials": {
            "api_key": "supersecret123",
            "password": "mypassword123",
        },
        "actions": [
            {"description": "Use access_token=abc123xyz"}
        ],
    }

    output = redact_sensitive_data(data)

    assert output["credentials"]["api_key"] == "[REDACTED]"
    assert output["credentials"]["password"] == "[REDACTED]"
    assert "abc123xyz" not in output["actions"][0]["description"]
    assert output["objective"] == "Prepare a report"


def test_redaction_does_not_modify_original_data():
    data = {"password": "secret123"}

    output = redact_sensitive_data(data)

    assert data["password"] == "secret123"
    assert output["password"] == "[REDACTED]"
