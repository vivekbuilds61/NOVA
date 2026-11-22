import asyncio
from uuid import uuid4
from nova.application.policy import evaluate_plan
from nova.application.redaction import redact_sensitive_text
from nova.domain.schemas import CommandResponse

class CommandService:
    def __init__(self, router, audit): self.router, self.audit = router, audit
    async def handle(self, request, request_id):
        command_id = str(uuid4())
        plan = await self.router.create_plan(request.command, request.context)
        plan, reasons = evaluate_plan(plan, request.autonomy)
        approval = any(action.requires_approval for action in plan.actions)
        status = "awaiting_approval" if approval else "planned"
        audit_id = await asyncio.to_thread(self.audit.record, command_id=command_id, request_id=request_id, command_text=redact_sensitive_text(request.command), provider=self.router.provider_name, status=status, plan=plan.model_dump(mode="json"), policy_reasons=reasons)
        return CommandResponse(command_id=command_id, request_id=request_id, status=status, provider=self.router.provider_name, plan=plan, approval_required=approval, policy_reasons=reasons, audit_id=audit_id)
