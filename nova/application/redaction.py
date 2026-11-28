
import re


KEY_VALUE_PATTERN = re.compile(
    r"""(?i)\b(
        [a-z0-9_]*api[_-]?key
        |[a-z0-9_]*access[_-]?token
        |[a-z0-9_]*refresh[_-]?token
        |[a-z0-9_]*client[_-]?secret
        |password
        |secret
    )\b\s*[:=]\s*(
        "(?:[^"\\]|\\.)*"
        |'(?:[^'\\]|\\.)*'
        |[^\s,;]+
    )""",
    re.VERBOSE,
)

OPENAI_KEY_PATTERN = re.compile(
    r"\bsk-[A-Za-z0-9_-]{12,}\b"
)

BEARER_PATTERN = re.compile(
    r"\bBearer\s+[A-Za-z0-9._~+/-]+=*",
    re.IGNORECASE,
)


def redact_sensitive_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("value must be a string")

    value = KEY_VALUE_PATTERN.sub(
        lambda match: f"{match.group(1)}=[REDACTED]",
        value,
    )

    value = OPENAI_KEY_PATTERN.sub(
        "[REDACTED_TOKEN]",
        value,
    )

    value = BEARER_PATTERN.sub(
        "Bearer [REDACTED]",
        value,
    )

    return value

from collections.abc import Mapping


SENSITIVE_FIELD_PATTERN = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"client[_-]?secret|password|secret)"
)


def redact_sensitive_data(value):
    """Recursively redact sensitive values in structured data."""

    if isinstance(value, Mapping):
        sanitized = {}

        for key, item in value.items():
            if isinstance(key, str) and SENSITIVE_FIELD_PATTERN.search(key):
                sanitized[key] = "[REDACTED]"
            else:
                sanitized[key] = redact_sensitive_data(item)

        return sanitized

    if isinstance(value, list):
        return [redact_sensitive_data(item) for item in value]

    if isinstance(value, tuple):
        return tuple(redact_sensitive_data(item) for item in value)

    if isinstance(value, str):
        return redact_sensitive_text(value)

    return value
