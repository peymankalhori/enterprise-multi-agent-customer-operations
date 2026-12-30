import logging
import uuid
from typing import Any

from langgraph.types import interrupt
from sqlalchemy import select

from app.database.session import AsyncSessionLocal
from app.graph.state import AgentState
from app.models.enums import ApprovalStatus, WorkflowStatus
from app.models.workflow import ApprovalRequest, WorkflowRun
from app.services.approval_intent import classify_approval_intent

logger = logging.getLogger(__name__)


async def approval_gate(state: AgentState) -> dict[str, Any]:
    if state.get("synthesis_status") != "completed":
        return {}

    intent = classify_approval_intent(state.get("user_message", ""))

    if not intent.requires_approval:
        return {
            "needs_human_approval": False,
            "approval_status": None,
        }

    workflow_run_id = state.get("workflow_run_id")
    if not workflow_run_id:
        error = "Sensitive action requested without workflow_run_id."
        return {
            "status": "failed",
            "needs_human_approval": False,
            "errors": [error],
            "final_response": (
                "درخواست اقدام مالی شناسایی شد، اما امکان ثبت تأیید "
                "انسانی وجود نداشت. هیچ اقدامی انجام نشد."
            ),
        }

    try:
        run_uuid = uuid.UUID(workflow_run_id)

        async with AsyncSessionLocal() as db:
            workflow = await db.get(WorkflowRun, run_uuid)
            if workflow is None:
                raise ValueError("WorkflowRun was not found.")

            result = await db.execute(
                select(ApprovalRequest)
                .where(
                    ApprovalRequest.workflow_run_id == run_uuid,
                    ApprovalRequest.action_type == intent.action_type,
                )
                .order_by(ApprovalRequest.requested_at.desc())
                .limit(1)
            )
            approval = result.scalar_one_or_none()

            if approval is None:
                approval = ApprovalRequest(
                    workflow_run_id=run_uuid,
                    action_type=intent.action_type,
                    reason=intent.reason or "Sensitive action requested.",
                    payload={
                        "customer_id": state.get("customer_id"),
                        "simulation": True,
                        "execution_enabled": False,
                    },
                    status=ApprovalStatus.PENDING,
                    requested_by="customer",
                )
                db.add(approval)
                workflow.status = WorkflowStatus.WAITING_FOR_APPROVAL
                workflow.current_node = "approval_gate"
                await db.commit()
                await db.refresh(approval)

            approval_id = approval.id
            should_interrupt = (
                approval.status == ApprovalStatus.PENDING
            )
            interrupt_payload = {
                "approval_request_id": str(approval.id),
                "workflow_run_id": workflow_run_id,
                "action_type": approval.action_type,
                "reason": approval.reason,
                "status": approval.status.value,
            }

    except Exception as exc:
        logger.exception("Could not create or load approval request")
        return {
            "status": "failed",
            "needs_human_approval": False,
            "errors": [str(exc)],
            "final_response": (
                "در ثبت درخواست تأیید انسانی خطایی رخ داد. "
                "هیچ عملیات مالی اجرا نشده است."
            ),
        }

    # Keep interrupt outside try/except: LangGraph uses it to pause execution.
    if should_interrupt:
        interrupt(interrupt_payload)

    try:
        async with AsyncSessionLocal() as db:
            approval = await db.get(ApprovalRequest, approval_id)
            workflow = await db.get(WorkflowRun, run_uuid)

            if approval is None or workflow is None:
                raise ValueError(
                    "Approval request or workflow was not found."
                )

            if approval.status == ApprovalStatus.PENDING:
                return {
                    "approval_request_id": str(approval.id),
                    "needs_human_approval": True,
                    "approval_status": ApprovalStatus.PENDING.value,
                    "status": "waiting_for_approval",
                    "final_response": (
                        "درخواست شما ثبت شده و در انتظار تصمیم اپراتور است."
                    ),
                }

            if approval.status == ApprovalStatus.APPROVED:
                response = (
                    "درخواست شما توسط اپراتور تأیید شد. "
                    "اما اجرای عملیات مالی در نسخه فعلی فعال نیست؛ "
                    "هیچ بازپرداخت واقعی انجام نشده است."
                )
                workflow.status = WorkflowStatus.COMPLETED
                workflow.current_node = "approval_recorded"
                workflow.final_response = response
                workflow.completed_at = approval.decided_at
                await db.commit()

                return {
                    "approval_request_id": str(approval.id),
                    "needs_human_approval": False,
                    "approval_status": ApprovalStatus.APPROVED.value,
                    "approval_decision_note": approval.decision_note,
                    "status": "completed",
                    "final_response": response,
                }

            if approval.status == ApprovalStatus.REJECTED:
                response = (
                    "درخواست شما توسط اپراتور رد شد. "
                    "هیچ عملیات مالی اجرا نشده است."
                )
                workflow.status = WorkflowStatus.COMPLETED
                workflow.current_node = "approval_rejected"
                workflow.final_response = response
                workflow.completed_at = approval.decided_at
                await db.commit()

                return {
                    "approval_request_id": str(approval.id),
                    "needs_human_approval": False,
                    "approval_status": ApprovalStatus.REJECTED.value,
                    "approval_decision_note": approval.decision_note,
                    "status": "completed",
                    "final_response": response,
                }

            raise ValueError(
                f"Unsupported approval status: {approval.status.value}"
            )

    except Exception as exc:
        logger.exception("Could not process approval decision")
        return {
            "status": "failed",
            "needs_human_approval": False,
            "errors": [str(exc)],
            "final_response": (
                "بررسی تصمیم اپراتور با خطا مواجه شد. "
                "هیچ عملیات مالی اجرا نشده است."
            ),
        }