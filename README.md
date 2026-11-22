# NOVA — Production-oriented Personal AI

Phase 1 provides a secure command foundation: FastAPI, request IDs, API-key authentication, hybrid planning (mock/Ollama/OpenAI), deterministic policy checks, SQLite audit, CLI and tests.

**Phase 1 is planning-only.** It cannot send email, alter calendars, submit applications, run shell commands or control your desktop.

## Windows setup
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Put the generated value in `NOVA_API_KEY`, then run:
```powershell
uvicorn nova.interfaces.api.main:app --reload --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs. Start with `NOVA_MODEL_PROVIDER=mock`. For local Ollama use `ollama`; for cloud use `openai` and configure `NOVA_OPENAI_API_KEY`.

## API example
```powershell
$headers = @{ "X-NOVA-API-Key" = "YOUR_LOCAL_API_KEY" }
$body = @{ command = "Research three AI agent frameworks"; autonomy = "mixed"; context = @{} } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/commands" -Headers $headers -ContentType "application/json" -Body $body
```

## Tests
`pytest -q`

## Production hardening still required
This is a production-oriented foundation, not a certified production deployment. Before public exposure add TLS, managed secrets, PostgreSQL, Redis, rate limiting, centralized telemetry, backups, dependency scanning, penetration testing and a real identity provider. SQLite audit data is plaintext; protect the host and disk. Never commit `.env`.

## Roadmap
1. Core API, hybrid router, policy and audit (included).
2. LangGraph supervisor, typed agent contracts and checkpoints.
3. MCP gateway, tool registry and approval lifecycle.
4. PostgreSQL memory, episodic/semantic retrieval and retention controls.
5. Voice pipeline (STT, turn manager, TTS).
6. Isolated browser and desktop automation.
7. Career, email, calendar, research and personal agents.
8. Background workers, schedules, events and notifications.
9. Evaluation, tracing, reliability and security testing.
10. React dashboard, Windows desktop packaging and deployment.
