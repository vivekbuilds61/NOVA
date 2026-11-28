
import asyncio
from uuid import uuid4

from nova.application.policy import evaluate_plan
from nova.application.redaction import (
    redact_sensitive_text,
    redact_sensitive_data,
)
from nova.domain.schemas import CommandResponse


class CommandService:
    def __init__(self, router, audit):
        self.router = router
        self.audit = audit

    async def handle(self, request, request_id):
        # Generate a unique command ID.
        command_id = str(uuid4())

        # Generate an execution plan using the configured model.
        plan = await self.router.create_plan(
            request.command,
            request.context,
        )

        # Evaluate the plan against NOVA's security policies.
        plan, reasons = evaluate_plan(
            plan,
            request.autonomy,
        )

        # Determine whether human approval is required.
        approval = any(
            action.requires_approval
            for action in plan.actions
        )

        status = (
            "awaiting_approval"
            if approval
            else "planned"
        )

        # Create sanitized copies for audit storage.
        audit_plan = redact_sensitive_data(
            plan.model_dump(mode="json")
        )

        audit_policy_reasons = redact_sensitive_data(
            reasons
        )

        audit_command = redact_sensitive_text(
            request.command
        )

        # Store the sanitized audit record.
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

        # Return the original execution plan.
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
