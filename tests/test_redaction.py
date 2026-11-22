from nova.application.redaction import redact_sensitive_text

def test_secret_is_redacted():
    output = redact_sensitive_text("api_key=supersecret123")
    assert "supersecret123" not in output and "REDACTED" in output
