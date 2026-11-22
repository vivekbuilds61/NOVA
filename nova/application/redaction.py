import re
PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)\s*[:=]\s*([^\s,;]+)"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*", re.IGNORECASE),
]
def redact_sensitive_text(value: str) -> str:
    value = PATTERNS[0].sub(r"\1=[REDACTED]", value)
    value = PATTERNS[1].sub("[REDACTED_TOKEN]", value)
    return PATTERNS[2].sub("Bearer [REDACTED]", value)
