# NOVA architecture decisions

- Start as a modular monolith with isolated background workers; split services only when scaling or isolation requires it.
- Bounded contexts: interaction, identity/access, model routing, orchestration, tools, memory, governance, background operations, observability/evaluation.
- Hybrid routing considers task complexity, data classification, latency/cost and availability. Sensitive data defaults local; no silent cloud fallback.
- Agent task envelopes carry task ID, objective, allowed tools, data classification, deadline, budget and cancellation signal. Agents cannot expand permissions.
- Lifecycle: RECEIVED -> VALIDATED -> PLANNED -> POLICY_CHECKED -> AWAITING_APPROVAL -> EXECUTING -> VERIFYING -> COMPLETED / FAILED / PARTIAL.
- Reliability: bounded retries, timeouts, cancellation, idempotency keys for side effects and compensating actions where possible.
- Security: scoped OAuth, managed secrets, redacted logs, tool allowlists, sandboxed desktop/shell, prompt-injection defenses and auditable approvals.
- Phase 1 uses SQLite locally. Production deployment should migrate to PostgreSQL + pgvector, Redis, encrypted backups and retention controls.
