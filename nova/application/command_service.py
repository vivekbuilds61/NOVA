
import asyncio
from uuid import uuid4

from nova.application.policy import evaluate_plan
from nova.application.redaction import (
    redact_sensitive_text,
    redact_sensitive_data,
)
from nova.domain.schemas import CommandResponse


class AuditPersistenceError(Exception):
    """Raised when NOVA cannot persist a command audit record."""


class CommandService:
    def __init__(self, router, audit, dispatcher=None):
        self.router = router
        self.audit = audit
        self.dispatcher = dispatcher

    async def handle(self, request, request_id):
        command_id = str(uuid4())

        plan = await self.router.create_plan(
            request.command,
            request.context,
        )

        # Apply security policy before any agent dispatch.
        plan, reasons = evaluate_plan(
            plan,
            request.autonomy,
        )

        approval = any(
            action.requires_approval
            for action in plan.actions
        )

        status = (
            "awaiting_approval"
            if approval
            else "planned"
        )

        # Dispatch only after policy evaluation.
        # The dispatcher skips actions requiring approval.
        if self.dispatcher is not None:
            await self.dispatcher.dispatch(plan)

        audit_plan = redact_sensitive_data(
            plan.model_dump(mode="json")
        )

        audit_policy_reasons = redact_sensitive_data(
            reasons
        )

        audit_command = redact_sensitive_text(
            request.command
        )

        # Persist the audit record. Fail closed if this fails.
        try:
            audit_id = await asyncio.to_thread(
                self.audit.record,
                command_id=command_id,
                request_id=request_id,
                command_text=audit_command,
                provider=self.router.provider_name,
                status=status,
                plan=audit_plan,
                policy_reasons=audit_policy_reasons,
            )
        except Exception as exc:
            raise AuditPersistenceError(
                "Failed to persist command audit record."
            ) from exc

        return CommandResponse(
            command_id=command_id,
            request_id=request_id,
            status=status,
            provider=self.router.provider_name,
            plan=plan,
            approval_required=approval,
            policy_reasons=reasons,
            audit_id=audit_id,
        )
